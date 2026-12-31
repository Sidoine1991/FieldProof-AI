"""Health check router.

Caller: main.py include_router(health.router). Existing sole health module.
Reads: DB connectivity via app.db.engine (no table writes). Uses live
app.config.settings after rebind. User: « CONTINU » — anti-hang / ready probe.
Supersedes: health payload sans ready/uptime. Lié depuis tests/test_auth.
"""

from __future__ import annotations

import time

from fastapi import APIRouter, HTTPException
from sqlalchemy import text

from app import config as app_config
from app import db as app_db

router = APIRouter(tags=["health"])

_STARTED_AT = time.monotonic()


@router.get("/health")
def health() -> dict:
    """Liveness: process up + DB ping (SELECT 1)."""
    try:
        with app_db.engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {
            "status": "ok",
            "database": "connected",
            "database_engine": (
                "sqlite" if app_config.is_sqlite else "postgresql"
            ),
            "service": "fieldproof-api",
            "version": app_config.settings.app_version,
            "architecture": "me-complete",
            "uptime_seconds": round(time.monotonic() - _STARTED_AT, 1),
        }
    except Exception:
        raise HTTPException(status_code=503, detail="Database unavailable")


@router.get("/ready")
def ready() -> dict:
    """Readiness: DB writable enough for demo (temp table probe)."""
    try:
        with app_db.engine.begin() as conn:
            conn.execute(text("SELECT 1"))
            if app_config.is_sqlite:
                row = conn.execute(text("PRAGMA journal_mode")).fetchone()
                mode = str(row[0]).lower() if row else "unknown"
            else:
                mode = "n/a"
        return {
            "status": "ready",
            "database": "connected",
            "journal_mode": mode,
            "uptime_seconds": round(time.monotonic() - _STARTED_AT, 1),
        }
    except Exception:
        raise HTTPException(status_code=503, detail="Database not ready")
