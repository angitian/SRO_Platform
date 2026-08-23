"""
Cookie helpers for httpOnly JWT storage (Phase 2.1).

Sets access and refresh tokens as httpOnly cookies to mitigate XSS token theft
from localStorage. Also provides CSRF double-submit cookie for state-changing
requests (Phase 2.2).

During the transition period, login/register/refresh endpoints still return
tokens in the JSON body so existing Bearer-header clients keep working.
"""

from __future__ import annotations

import secrets
from typing import Any, Dict, Optional

from fastapi import Response

from app.config.settings import settings


def _cookie_params() -> Dict[str, Any]:
    """Build common Set-Cookie kwargs from settings."""
    params: Dict[str, Any] = {
        "httponly": True,
        "secure": settings.cookie_secure,
        "samesite": settings.cookie_samesite,
        "path": "/",
    }
    if settings.cookie_domain:
        params["domain"] = settings.cookie_domain
    return params


def set_auth_cookies(response: Response, access_token: str, refresh_token: str) -> None:
    """Attach access + refresh tokens as httpOnly cookies to a response."""
    params = _cookie_params()
    response.set_cookie(
        key=settings.cookie_access_name,
        value=access_token,
        max_age=settings.cookie_access_max_age,
        **params,
    )
    response.set_cookie(
        key=settings.cookie_refresh_name,
        value=refresh_token,
        max_age=settings.cookie_refresh_max_age,
        **params,
    )


def clear_auth_cookies(response: Response) -> None:
    """Remove auth cookies on logout."""
    params = _cookie_params()
    params.pop("max_age", None)
    response.delete_cookie(key=settings.cookie_access_name, **params)
    response.delete_cookie(key=settings.cookie_refresh_name, **params)


def set_csrf_cookie(response: Response, token: Optional[str] = None) -> str:
    """Set the double-submit CSRF cookie. Returns the token so the caller can
    also expose it to the client (e.g. via JSON body) for the first request."""
    token = token or secrets.token_urlsafe(32)
    params = _cookie_params()
    # CSRF cookie must NOT be httpOnly — JS must read it to echo back in header.
    params["httponly"] = False
    response.set_cookie(
        key=settings.csrf_cookie_name,
        value=token,
        max_age=settings.cookie_refresh_max_age,
        **params,
    )
    return token


def clear_csrf_cookie(response: Response) -> None:
    params = _cookie_params()
    params.pop("max_age", None)
    params["httponly"] = False
    response.delete_cookie(key=settings.csrf_cookie_name, **params)
