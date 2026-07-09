"""
SRO App V2 Main 
FastAPI Application for SRO App V2
"""

import logging

# Configure logging at the very beginning
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.config.settings import settings
from app.config.database import create_tables
from app.api.router import api_router, configure_middleware, configure_exception_handlers
from app.scheduler import start_scheduler, scheduler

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
    lifespan=lifespan
)

# Configure middleware and exception handlers FIRST (they become inner layers)
configure_middleware(app)
configure_exception_handlers(app)

# CORS must be added LAST via add_middleware so it becomes the outermost layer.
# Starlette reverses the middleware list when building the stack, so the LAST
# add_middleware call = FIRST to process requests = OUTERMOST.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3005",
        "http://127.0.0.1:3005",
        "http://127.0.0.1:51097",
        "http://localhost:51097"
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
    allow_headers=["*"],
)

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

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "version": settings.app_version,
        "database": "connected"  # TODO: Add actual database health check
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
