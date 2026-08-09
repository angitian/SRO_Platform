"""
Application Settings Configuration using Pydantic Settings
"""

from pydantic_settings import BaseSettings
from typing import Optional, List
from pydantic import field_validator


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
    google_client_secret: Optional[str] = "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"
    
    # CORS Settings
    allowed_origins: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3005",
        "http://127.0.0.1:3005",
        "http://localhost:51097",
        "http://127.0.0.1:51097",
        "https://app.kru-platform.com",
    ]

    @field_validator("allowed_origins", mode="before")
    @classmethod
    def parse_allowed_origins(cls, v):
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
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
