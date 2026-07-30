"""
Main API Router for SRO App V2
"""

import time
import re
import logging
from typing import Dict, List
from fastapi import APIRouter, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from app.config.database import check_database_health
from app.config.settings import settings

from app.api.v1 import auth, users, projects, documents, user_plugins, extraction_runs
from app.api.v1.kru import router as kru_router

from app.api.v1.admin import router as admin_router
from app.api.v1.encryption import router as encryption_router
from app.api.v1.students import router as students_router
from app.api.v1.curriculum import router as curriculum_router
from app.api.v1.analytics import router as analytics_router
from app.api.v1.teacher_profile import router as teacher_profile_router
from app.api.v1.student_performances import router as student_performances_router
from app.api.v1.teacher_consents import router as teacher_consents_router
from app.api.v1.ai_narrative_dataset import router as ai_narrative_router

# Configure logging
logger = logging.getLogger(__name__)

# Main API router
api_router = APIRouter()

# API versioning
v1_router = APIRouter(prefix="/api/v1", tags=["v1"])

# Include v1 routers
v1_router.include_router(auth.router, prefix="/auth", tags=["authentication"])
v1_router.include_router(users.router, prefix="/users", tags=["users"])
v1_router.include_router(projects.router, prefix="/projects", tags=["projects"])
v1_router.include_router(documents.router, prefix="/documents", tags=["documents"])
v1_router.include_router(user_plugins.router, tags=["user-plugins"])
v1_router.include_router(extraction_runs.router, tags=["extraction-runs"])
v1_router.include_router(kru_router)

v1_router.include_router(admin_router, prefix="/admin", tags=["admin"])
v1_router.include_router(encryption_router, prefix="/encryption", tags=["encryption"])
v1_router.include_router(students_router, prefix="/students", tags=["students"])
v1_router.include_router(curriculum_router, prefix="/curriculum", tags=["curriculum"])
v1_router.include_router(analytics_router, prefix="/analytics", tags=["analytics"])
v1_router.include_router(teacher_profile_router, prefix="/teacher-profile", tags=["teacher-profile"])
v1_router.include_router(student_performances_router, prefix="/student-performances", tags=["student-performances"])
v1_router.include_router(teacher_consents_router, prefix="/teacher-consents", tags=["teacher-consents"])
v1_router.include_router(ai_narrative_router, prefix="/ai-narrative-dataset", tags=["ai-narrative-dataset"])

# Include v1 router in main API router
api_router.include_router(v1_router)


@api_router.get("/health", tags=["health"])
async def health_check():
    """Health check endpoint with DB status"""
    db_health = await check_database_health()
    db_status = db_health.get("status", "unhealthy")
    return {
        "status": "healthy" if db_status == "healthy" else "degraded",
        "timestamp": time.time(),
        "version": "2.0.0",
        "database": "connected" if db_status == "healthy" else f"unhealthy: {db_health.get('error', 'unknown')}"
    }


@api_router.get("/", tags=["root"])
async def root():
    """Root endpoint"""
    return {
        "message": "SRO App V2 API",
        "version": "2.0.0",
        "docs": "/docs",
        "health": "/health"
    }


# Middleware for request logging
async def log_requests(request: Request, call_next):
    """Log API requests"""
    start_time = time.time()
    
    # Log request
    logger.info(
        f"Request: {request.method} {request.url} "
        f"- Client: {request.client.host if request.client else 'unknown'}"
    )
    
    # Process request
    response = await call_next(request)
    
    # Log response
    process_time = time.time() - start_time
    logger.info(
        f"Response: {response.status_code} "
        f"- Time: {process_time:.4f}s"
    )
    
    # Add processing time header
    response.headers["X-Process-Time"] = str(process_time)
    
    return response


# CORS middleware configuration
def configure_cors(app):
    """Configure CORS middleware"""
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID", "Accept", "Origin", "X-Process-Time"],
    )


# Function-based CORS preflight handler (works with app.middleware("http") style)
async def cors_preflight_middleware(request: Request, call_next):
    """Handle CORS preflight OPTIONS requests at the outermost layer."""
    origin = request.headers.get("origin", "")
    if request.method == "OPTIONS" and origin in settings.allowed_origins:
        headers = {
            "Access-Control-Allow-Origin": origin,
            "Access-Control-Allow-Credentials": "true",
            "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, PATCH, OPTIONS",
            "Access-Control-Allow-Headers": "Authorization, Content-Type, X-Request-ID, Accept, Origin, X-Process-Time",
            "Access-Control-Max-Age": "86400",
        }
        return JSONResponse(content={"ok": True}, headers=headers)
    response = await call_next(request)
    if origin in settings.allowed_origins:
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Access-Control-Allow-Credentials"] = "true"
    return response


# Security headers middleware
async def add_security_headers(request: Request, call_next):
    """Add security headers to responses"""
    response = await call_next(request)
    
    # Add security headers
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    
    return response


# Rate limiting middleware (in-memory sliding window)
rate_limit_store: Dict[str, List[float]] = {}
_last_cleanup_time = time.time()
_CLEANUP_INTERVAL = 300  # 5 minutes

_RATE_LIMIT_RULES = [
    # Auth endpoints: max 15 requests per minute per IP
    (re.compile(r"^/api/v1/auth/(login|register)"), 15, 60),
    # AI Ingestion endpoints: max 30 requests per minute per IP
    (re.compile(r"^/api/v1/kru/(scan-metadata|extract|assess|scan-assessment|analyze-exam|upload-scores|generate-ai-diagnostic)"), 30, 60),
    # KRU write endpoints: max 60 requests per minute per IP
    (re.compile(r"^/api/v1/kru/"), 60, 60),
    # Project/document write endpoints: max 60 requests per minute per IP
    (re.compile(r"^/api/v1/(projects|documents)/"), 60, 60),
    # Admin endpoints: max 30 requests per minute per IP
    (re.compile(r"^/api/v1/admin/"), 30, 60),
    # Analytics endpoints: max 30 requests per minute per IP
    (re.compile(r"^/api/v1/analytics/"), 30, 60),
]

async def rate_limit_middleware(request: Request, call_next):
    """Sliding window rate limiting middleware for Auth and AI endpoints"""
    if request.method == "OPTIONS":
        return await call_next(request)

    global _last_cleanup_time
    now = time.time()

    # Periodic cleanup of expired entries
    if now - _last_cleanup_time > _CLEANUP_INTERVAL:
        expired_keys = [k for k, timestamps in rate_limit_store.items() if not timestamps or timestamps[-1] < now - 300]
        for k in expired_keys:
            rate_limit_store.pop(k, None)
        _last_cleanup_time = now

    client_ip = request.client.host if request.client else "unknown"
    path = request.url.path

    for pattern, max_reqs, window in _RATE_LIMIT_RULES:
        if pattern.search(path):
            key = f"{client_ip}:{path}"
            timestamps = rate_limit_store.get(key, [])
            valid_timestamps = [t for t in timestamps if now - t < window]

            if len(valid_timestamps) >= max_reqs:
                logger.warning(f"Rate limit exceeded for IP {client_ip} on path {path}")
                return JSONResponse(
                    status_code=429,
                    content={
                        "success": False,
                        "error": "Rate limit exceeded",
                        "detail": f"Too many requests. Limit is {max_reqs} requests per {window} seconds.",
                        "status_code": 429,
                        "path": path
                    }
                )

            valid_timestamps.append(now)
            rate_limit_store[key] = valid_timestamps
            break

    return await call_next(request)


def configure_middleware(app):
    """Configure all middleware using class-based add_middleware for reliable stack ordering."""
    from starlette.middleware.base import BaseHTTPMiddleware
    
    class CORSPreflightMiddleware(BaseHTTPMiddleware):
        async def dispatch(self, request: Request, call_next):
            origin = request.headers.get("origin", "")
            if request.method == "OPTIONS" and origin in settings.allowed_origins:
                headers = {
                    "Access-Control-Allow-Origin": origin,
                    "Access-Control-Allow-Credentials": "true",
                    "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, PATCH, OPTIONS",
                    "Access-Control-Allow-Headers": "Authorization, Content-Type, X-Request-ID, Accept, Origin, X-Process-Time, X-Connection-Pool, X-Cache",
                    "Access-Control-Max-Age": "86400",
                }
                return JSONResponse(content={"ok": True}, headers=headers)
            response = await call_next(request)
            if origin in settings.allowed_origins:
                response.headers["Access-Control-Allow-Origin"] = origin
                response.headers["Access-Control-Allow-Credentials"] = "true"
            return response

    class RateLimitMiddleware(BaseHTTPMiddleware):
        async def dispatch(self, request: Request, call_next):
            return await rate_limit_middleware(request, call_next)
    
    class SecurityHeadersMiddleware(BaseHTTPMiddleware):
        async def dispatch(self, request: Request, call_next):
            return await add_security_headers(request, call_next)
    
    class LogRequestsMiddleware(BaseHTTPMiddleware):
        async def dispatch(self, request: Request, call_next):
            return await log_requests(request, call_next)

    # Add middleware — first added = innermost, last added = outermost
    app.add_middleware(LogRequestsMiddleware)
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RateLimitMiddleware)
    app.add_middleware(CORSPreflightMiddleware)  # outermost — handles OPTIONS first


# Exception handlers


async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions"""
    origin = request.headers.get("origin", "")
    allowed_origins = settings.allowed_origins
    cors_headers = {}
    if origin in allowed_origins:
        cors_headers["Access-Control-Allow-Origin"] = origin
        cors_headers["Access-Control-Allow-Credentials"] = "true"

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": exc.detail,
            "detail": exc.detail,
            "status_code": exc.status_code,
            "path": str(request.url.path)
        },
        headers=cors_headers,
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle validation exceptions"""
    errors = []
    for err in exc.errors():
        sanitized = {k: v for k, v in err.items() if k != "ctx"}
        if "ctx" in err:
            ctx = {k: str(v) for k, v in err["ctx"].items()}
            sanitized["ctx"] = ctx
        errors.append(sanitized)
    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "error": "Validation error",
            "details": errors,
            "status_code": 422,
            "path": str(request.url.path)
        }
    )


async def general_exception_handler(request: Request, exc: Exception):
    """Handle general exceptions"""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)

    origin = request.headers.get("origin", "")
    cors_headers = {}
    if origin in settings.allowed_origins:
        cors_headers["Access-Control-Allow-Origin"] = origin
        cors_headers["Access-Control-Allow-Credentials"] = "true"

    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": "Internal server error",
            "detail": "Internal server error",
            "status_code": 500,
            "path": str(request.url.path)
        },
        headers=cors_headers,
    )


def configure_exception_handlers(app):
    """Configure exception handlers"""
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(Exception, general_exception_handler)
