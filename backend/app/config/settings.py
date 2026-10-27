"""
Application Settings Configuration using Pydantic Settings
"""

import logging
from pydantic_settings import BaseSettings
from typing import Optional, List
from pydantic import field_validator

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    """Main application settings"""
    
    # Application Settings
    app_name: str = "SRO App V2"
    app_version: str = "2.0.0"
    debug: bool = False
    
    # PostgreSQL Database Settings
    database_url: str = "sqlite+aiosqlite:///./test.db"
    database_host: str = "localhost"
    database_port: int = 5432
    database_user: str = "postgres"
    database_password: Optional[str] = None
    database_name: str = "sro_app"

    # Admin seed password (env: POSTGRES_ADMIN_PASSWORD) — used by the
    # boot-time admin seed on PostgreSQL so fresh volumes always have the
    # canonical admin@sro.app account; leave unset to skip seeding.
    postgres_admin_password: Optional[str] = None
    
    # Database Pool Settings
    db_pool_size: int = 10
    db_max_overflow: int = 20
    db_pool_timeout: int = 30
    db_pool_recycle: int = 3600
    
    # AI Model Settings
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    gemini_api_key: Optional[str] = None
    
    # Model Configuration
    openai_model: str = "gpt-4-turbo-preview"
    anthropic_model: str = "claude-3-sonnet-20240229"
    gemini_model: str = "gemini-2.5-flash-lite"
    max_tokens: int = 4096
    temperature: float = 0.7
    
    # Redis Settings
    redis_url: str = "redis://localhost:6379/0"
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0
    redis_password: Optional[str] = None
    
    # Performance Thresholds
    max_concurrent_requests: int = 100
    request_timeout: int = 300
    max_file_size_mb: int = 100
    
    # TPM (Tokens Per Minute) Settings
    tpm_limit: int = 3200000  # 80% of 4M limit
    tpm_window_seconds: int = 60
    
    # Security Settings
    secret_key: Optional[str] = None
    platform_master_salt: Optional[str] = None
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 480
    google_client_id: str = "384275097861-ahrdbava2ppl39vc6epchc5jgh0dsgs1.apps.googleusercontent.com"
    google_client_secret: Optional[str] = None
    
    # CORS Settings
    # Dev: localhost:3000 (npm run dev), 3001 (alt/preview)
    # Prod: same-origin via nginx (CORS not exercised); add deployed domains here.
    # Override via ALLOWED_ORIGINS env var (comma-separated) for production.
    allowed_origins: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
        "https://app.kru-platform.com",
    ]

    # Cookie Settings (httpOnly JWT storage — Phase 2.1)
    cookie_secure: bool = False  # PRODUCTION: must set COOKIE_SECURE=true in env (requires HTTPS)
    cookie_samesite: str = "lax"  # lax | strict | none
    cookie_domain: Optional[str] = None  # Set for cross-subdomain in production
    cookie_access_name: str = "sro_access_token"
    cookie_refresh_name: str = "sro_refresh_token"
    cookie_access_max_age: int = 86400  # 1 day (seconds)
    cookie_refresh_max_age: int = 604800  # 7 days (seconds)

    # CSRF Settings (double-submit cookie pattern — Phase 2.2)
    csrf_secret: Optional[str] = None
    csrf_cookie_name: str = "sro_csrf_token"
    csrf_header_name: str = "X-CSRF-Token"
    csrf_enabled: bool = True
    csrf_safe_methods: List[str] = ["GET", "HEAD", "OPTIONS", "TRACE"]

    # Observability Settings (Phase 3)
    sentry_dsn: Optional[str] = None
    sentry_environment: str = "development"
    sentry_traces_sample_rate: float = 0.1
    metrics_enabled: bool = True
    metrics_path: str = "/metrics"
    structured_logging: bool = False  # True → JSON formatter in production

    @field_validator("allowed_origins", mode="before")
    @classmethod
    def parse_allowed_origins(cls, v):
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    @field_validator("secret_key")
    @classmethod
    def validate_secret_key(cls, v):
        """Validate SECRET_KEY on startup — reject defaults and short keys."""
        # Known weak/placeholder values that must never be used in production.
        _WEAK_KEYS = {
            "changeme", "secret", "your-secret-key", "change-me",
            "supersecret", "secretkey", "your_secret_key_here",
            "replace-me", "default-secret", "dev-secret",
        }
        if v is None:
            logger.warning(
                "SECRET_KEY is not set. JWT tokens will use a random ephemeral key. "
                "Set SECRET_KEY in environment for production."
            )
            return v
        if len(v) < 32:
            raise ValueError(
                "SECRET_KEY must be at least 32 characters long for security. "
                "Current length: %d. Generate a strong key with: "
                "`python -c \"import secrets; print(secrets.token_hex(32))\"`" % len(v)
            )
        if v.lower() in _WEAK_KEYS:
            raise ValueError(
                "SECRET_KEY appears to be a known default/placeholder value. "
                "Generate a unique strong key with: "
                "`python -c \"import secrets; print(secrets.token_hex(32))\"`"
            )
        return v
    
    # Logging Settings
    log_level: str = "INFO"
    log_file: str = "logs/app.log"
    
    # OBEC Curriculum SQLite DB path
    obec_db_path: Optional[str] = None
    
    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "allow"


# Create global settings instance
settings = Settings()
