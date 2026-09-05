"""Central LLM usage recorder + cost constants.

Single source of truth for token-cost estimation and ``LLMUsageLog``
persistence. All LLM call sites should use :func:`record_llm_usage` instead
of building ``LLMUsageLog`` rows inline, so cost math and sanitization stay
consistent.
"""

from __future__ import annotations

import logging
import time
from typing import Any, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit_sanitize import truncate_for_log

logger = logging.getLogger(__name__)

# ── Cost constants (single source of truth) ──────────────────────────────────
# Gemini 1.5 Flash-ish defaults; override per-task if a model has a different
# price sheet. Values are USD per 1,000,000 tokens.
INPUT_USD_PER_1M: float = 0.10
OUTPUT_USD_PER_1M: float = 0.40
THB_PER_USD: float = 36.5


def estimate_cost_usd(prompt_tokens: int, output_tokens: int) -> float:
    """Estimate USD cost from token counts using the central rate constants."""
    return (prompt_tokens or 0) * (INPUT_USD_PER_1M / 1_000_000) + \
           (output_tokens or 0) * (OUTPUT_USD_PER_1M / 1_000_000)


def estimate_cost_thb(prompt_tokens: int, output_tokens: int) -> float:
    """Estimate THB cost from token counts."""
    return estimate_cost_usd(prompt_tokens, output_tokens) * THB_PER_USD


def _extract_tokens(usage_meta: Optional[dict[str, Any]]) -> tuple[int, int, int]:
    """Pull (prompt, output, total) token counts from a provider usage dict.

    Handles Gemini-style keys (``promptTokenCount`` / ``candidatesTokenCount``)
    and OpenAI-style keys (``prompt_tokens`` / ``completion_tokens``).
    """
    if not usage_meta:
        return 0, 0, 0
    prompt = (
        usage_meta.get("promptTokenCount")
        or usage_meta.get("prompt_tokens")
        or usage_meta.get("input_tokens")
        or 0
    )
    output = (
        usage_meta.get("candidatesTokenCount")
        or usage_meta.get("completion_tokens")
        or usage_meta.get("output_tokens")
        or 0
    )
    total = (
        usage_meta.get("totalTokenCount")
        or usage_meta.get("total_tokens")
        or (prompt + output)
    )
    return int(prompt), int(output), int(total)


async def record_llm_usage(
    db: AsyncSession,
    *,
    user_id: Any,
    task_type: str,
    provider: str,
    model: str,
    usage_meta: Optional[dict[str, Any]] = None,
    latency_ms: Optional[int] = None,
    success: bool = True,
    error_message: Optional[str] = None,
    exam_batch_id: Any = None,
    prompt_tokens: Optional[int] = None,
    output_tokens: Optional[int] = None,
    total_tokens: Optional[int] = None,
) -> None:
    """Persist a single LLM call's telemetry to ``llm_usage_log``.

    Token counts are read from ``usage_meta`` (provider metadata) unless
    explicitly overridden via ``prompt_tokens`` / ``output_tokens`` /
    ``total_tokens``. Cost is always derived from the central constants.

    ``error_message`` is truncated to 2000 chars and never echoes prompt
    content (the caller is responsible for not passing raw prompt text).
    """
    p_tok, o_tok, t_tok = _extract_tokens(usage_meta)
    if prompt_tokens is not None:
        p_tok = int(prompt_tokens)
    if output_tokens is not None:
        o_tok = int(output_tokens)
    if total_tokens is not None:
        t_tok = int(total_tokens)
    elif prompt_tokens is not None or output_tokens is not None:
        t_tok = p_tok + o_tok

    cost_usd = estimate_cost_usd(p_tok, o_tok)
    cost_thb = cost_usd * THB_PER_USD

    # Deferred import to avoid circular dependency with plugins.kru.models
    from plugins.kru.models import LLMUsageLog

    log = LLMUsageLog(
        user_id=str(user_id) if user_id else None,
        exam_batch_id=exam_batch_id,
        provider=provider,
        model=model,
        task_type=task_type,
        prompt_tokens=p_tok,
        output_tokens=o_tok,
        total_tokens=t_tok,
        estimated_cost_usd=round(cost_usd, 6),
        estimated_cost_thb=round(cost_thb, 4),
        latency_ms=latency_ms,
        success=success,
        error_message=truncate_for_log(error_message, 2000),
    )
    db.add(log)
    # Caller is responsible for commit (most call sites already commit at
    # the end of the request). We only flush so an ID is available if needed.
    try:
        await db.flush()
    except Exception as exc:
        logger.warning("record_llm_usage flush failed (non-fatal): %s", exc)


class LLMCallTimer:
    """Context manager that measures wall-clock latency of an LLM call.

    Usage::

        with LLMCallTimer() as t:
            raw = await llm.chat(messages=...)
        # t.latency_ms is available after the block exits.
    """

    def __init__(self) -> None:
        self.latency_ms: Optional[int] = None
        self._start: Optional[float] = None

    def __enter__(self) -> "LLMCallTimer":
        self._start = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if self._start is not None:
            self.latency_ms = int((time.perf_counter() - self._start) * 1000)
