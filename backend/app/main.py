"""
SRO App V2 Main 
FastAPI Application for SRO App V2
"""

import logging

# Phase 3.3: Configure structured logging (JSON in prod, human-readable in dev)
from app.config.logging_config import configure_logging
configure_logging()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.config.settings import settings
from app.config.database import create_tables
from app.api.router import api_router, configure_middleware, configure_exception_handlers
from app.scheduler import start_scheduler, scheduler
from app.core.sentry import init_sentry
from app.core.metrics import setup_metrics

# Phase 3.1: Initialize Sentry error tracking (no-op if DSN not set)
init_sentry()

# Phase 3.6: Fail fast in production if SECRET_KEY is missing or invalid.
if not settings.debug and not settings.secret_key:
    raise RuntimeError(
        "FATAL: SECRET_KEY is not set in production mode. "
        "Refusing to start with an ephemeral JWT signing key. "
        "Set SECRET_KEY in the environment (>=32 chars, high entropy)."
    )

# Import all models so metadata is populated for create_all
from app.models.user import User  # noqa: F401
from app.models.project import Project  # noqa: F401
from app.models.document import Document  # noqa: F401
from app.models.text_chunk import TextChunk  # noqa: F401
from app.models.sro import SRO  # noqa: F401
from app.models.entity import Entity  # noqa: F401
from app.models.knowledge_graph import KnowledgeGraph  # noqa: F401

# KRU plugin models – must be imported so Base.metadata.create_all includes them
from plugins.kru.models import (  # noqa: F401
    School, Teacher, AcademicContext, LessonPlan, LearningObjective,
    AssessmentItem, Student, StudentPerformance, KRUSRORelationship,
    CurriculumStandard, KRUMetadata,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create database tables on startup and start scheduler"""
    await create_tables()
    start_scheduler()
    yield
    scheduler.shutdown()


# Create FastAPI application
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="SRO App V2 - Scientific Relationship Object Extraction System",
    debug=settings.debug,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Configure middleware (CORS, rate limit, security headers, logging)
# All middleware now uses class-based add_middleware for reliable stack ordering.
configure_middleware(app)
configure_exception_handlers(app)

# Phase 3.2: Prometheus metrics endpoint (no-op if package not installed)
setup_metrics(app)

# Include API router
app.include_router(api_router)

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "SRO App V2 API",
        "version": settings.app_version,
        "status": "running",
        "docs": "/docs",
        "health": "/health"
    }

from app.config.database import create_tables, check_database_health

@app.get("/health")
async def health_check():
    """Health check endpoint with real database health check"""
    db_health = await check_database_health()
    db_status = db_health.get("status", "unhealthy")
    return {
        "status": "healthy" if db_status == "healthy" else "degraded",
        "version": settings.app_version,
        "database": "connected" if db_status == "healthy" else f"unhealthy: {db_health.get('error', 'unknown')}"
    }

@app.get("/api")
async def api_info():
    """API information endpoint"""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "api_version": "v1",
        "endpoints": {
            "health": "/health",
            "docs": "/docs",
            "v1": "/api/v1"
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
