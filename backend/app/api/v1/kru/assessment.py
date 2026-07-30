# -*- coding: utf-8 -*-
"""Assessment, lesson plan and learning objective endpoints for KRU Plugin."""

from fastapi import APIRouter

from ._assessment_lesson import router as _lesson_router
from ._assessment_items import router as _items_router

router = APIRouter()
router.include_router(_lesson_router)
router.include_router(_items_router)
