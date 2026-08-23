"""
Redis service wrapper for distributed rate limiting (Phase 2.3).

Provides a sliding-window counter using a Lua script for atomicity. Falls back
to the legacy in-memory store when Redis is unavailable so local development
and CI without Redis keep working.
"""

from __future__ import annotations

import logging
import time
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

# ── Lua script: sliding window log ───────────────────────────────────────────
# KEYS[1] = rate limit key
# ARGV[1] = window size (seconds)
# ARGV[2] = max requests in window
# ARGV[3] = current timestamp (float seconds)
# Returns: 1 if allowed, 0 if rejected
_SLIDING_WINDOW_LUA = """
local key = KEYS[1]
local window = tonumber(ARGV[1])
local max_reqs = tonumber(ARGV[2])
local now = tonumber(ARGV[3])
local cutoff = now - window
-- Drop expired entries
redis.call('ZREMRANGEBYSCORE', key, '-inf', cutoff)
local count = redis.call('ZCARD', key)
if count >= max_reqs then
  return 0
end
redis.call('ZADD', key, now, now .. ':' .. math.random())
redis.call('EXPIRE', key, math.ceil(window) + 1)
return 1
"""


class RedisRateLimiter:
    """Sliding-window rate limiter backed by Redis with in-memory fallback."""

    def __init__(self, redis_url: Optional[str] = None):
        self._redis = None
        self._lua_sha: Optional[str] = None
        self._fallback_store: Dict[str, List[float]] = {}
        self._available = False
        if redis_url:
            try:
                import redis.asyncio as aioredis  # type: ignore

                self._redis = aioredis.from_url(
                    redis_url, decode_responses=False, socket_timeout=1.0
                )
                self._available = True
                logger.info("Redis rate limiter initialized: %s", redis_url)
            except Exception as exc:  # pragma: no cover - depends on env
                logger.warning(
                    "Redis unavailable (%s) — falling back to in-memory rate limiting.",
                    exc,
                )
                self._redis = None
                self._available = False
        else:
            logger.info(
                "No Redis URL configured — using in-memory rate limiting."
            )

    async def _ensure_lua(self) -> Optional[str]:
        if not self._redis or self._lua_sha:
            return self._lua_sha
        try:
            self._lua_sha = await self._redis.script_load(_SLIDING_WINDOW_LUA)
        except Exception as exc:
            logger.warning("Failed to load Lua script: %s", exc)
            self._available = False
        return self._lua_sha

    async def allow(self, key: str, max_reqs: int, window: int) -> bool:
        """Return True if the request is allowed, False if rate-limited."""
        now = time.time()
        if self._available and self._redis:
            try:
                sha = await self._ensure_lua()
                if sha:
                    result = await self._redis.evalsha(
                        sha, 1, key, str(window), str(max_reqs), str(now)
                    )
                    return int(result) == 1
            except Exception as exc:
                logger.warning(
                    "Redis rate limit check failed (%s) — using fallback.", exc
                )
                self._available = False
        # In-memory fallback
        return self._fallback_allow(key, max_reqs, window, now)

    def _fallback_allow(
        self, key: str, max_reqs: int, window: int, now: float
    ) -> bool:
        timestamps = self._fallback_store.get(key, [])
        valid = [t for t in timestamps if now - t < window]
        if len(valid) >= max_reqs:
            self._fallback_store[key] = valid
            return False
        valid.append(now)
        self._fallback_store[key] = valid
        return True

    async def close(self) -> None:
        if self._redis:
            try:
                await self._redis.close()
            except Exception:
                pass


# Module-level singleton — initialized lazily from settings
_limiter: Optional[RedisRateLimiter] = None


def get_rate_limiter() -> RedisRateLimiter:
    global _limiter
    if _limiter is None:
        from app.config.settings import settings

        _limiter = RedisRateLimiter(redis_url=settings.redis_url)
    return _limiter
