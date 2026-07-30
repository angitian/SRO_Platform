# -*- coding: utf-8 -*-
"""Score upload, preview, analytics, and report endpoints for KRU Plugin."""

from fastapi import APIRouter

from ._score_endpoints import router as _endpoints_router

router = APIRouter()
router.include_router(_endpoints_router)
