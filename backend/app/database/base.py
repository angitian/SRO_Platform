"""
Re-export Base from config.database so KRU plugin models can import via
    from app.database.base import Base
"""
from app.config.database import Base  # noqa: F401

__all__ = ["Base"]
