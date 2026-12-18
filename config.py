"""Application configuration for local development and cloud deployment."""

from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def _normalize_database_url(raw_url: str | None) -> str:
    """Normalize DATABASE_URL for SQLAlchemy, defaulting to local SQLite."""
    if not raw_url:
        return f"sqlite:///{(BASE_DIR / 'wastage.db').as_posix()}"
    if raw_url.startswith("postgres://"):
        return raw_url.replace("postgres://", "postgresql://", 1)
    return raw_url


class Config:
    """Default Flask configuration."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-pbl-wastage-secret-change-in-prod")
    SQLALCHEMY_DATABASE_URI = _normalize_database_url(os.environ.get("DATABASE_URL"))
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SAMPLE_DATA_PATH = BASE_DIR / "data" / "sample_wastage.csv"
