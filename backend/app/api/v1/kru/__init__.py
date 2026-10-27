# -*- coding: utf-8 -*-
"""KRU Plugin main router module."""

from fastapi import APIRouter

from .extraction import router as extraction_router
from .assessment import router as assessment_router
from .classroom import router as classroom_router
from .academic_context import router as academic_context_router
from .scores import router as scores_router
from .analytics import router as analytics_router
from ._training_dataset import router as training_dataset_router
from .timetable import router as timetable_router
from .timetable_variants import router as timetable_variants_router
from .timetable_schedules import router as timetable_schedules_router
from .calendar import router as calendar_router
from .govdoc import router as govdoc_router
from .staff_assignments import router as staff_assignments_router
from .subjects import router as subjects_router

# Combine routers
router = APIRouter(prefix="/kru", tags=["kru"])

# Include sub-routers directly without extra prefix so endpoints keep their paths
router.include_router(extraction_router)
router.include_router(assessment_router)
router.include_router(classroom_router)
router.include_router(academic_context_router)
router.include_router(scores_router)
router.include_router(analytics_router)
router.include_router(training_dataset_router)
router.include_router(timetable_router)
router.include_router(timetable_variants_router)
router.include_router(timetable_schedules_router)
router.include_router(calendar_router)
router.include_router(govdoc_router)
router.include_router(staff_assignments_router)
router.include_router(subjects_router)
