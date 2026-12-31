"""Behaviour under test: login JWT, /me, admin 401, /health + /ready.
Module: app.routers.auth, app.routers.admin, app.routers.health, app.deps.
Existing tests: this file (auth suite). User: « CONTINU » anti-hang ready probe.
"""

from __future__ import annotations

import os
from pathlib import Path

_TEST_DB = Path(__file__).resolve().parent / "test_fieldproof.db"
if _TEST_DB.exists():
    _TEST_DB.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB.as_posix()}"
os.environ["JWT_SECRET"] = "test-secret"
os.environ["DEMO_ADMIN_EMAIL"] = "admin@demo.fieldproof.local"
os.environ["DEMO_ADMIN_PASSWORD"] = "demo-admin-change-me"
os.environ["BOOTSTRAP_DEMO_ADMIN"] = "true"
os.environ["APP_ENV"] = "test"
os.environ["EMAIL_USER"] = ""
os.environ["EMAIL_PASS"] = ""

from fastapi.testclient import TestClient  # noqa: E402

from app.config import reload_settings  # noqa: E402
from app.db import init_db, rebind_engine  # noqa: E402

reload_settings()
rebind_engine()

from app.main import app  # noqa: E402
from app.routers.auth import ensure_demo_admin  # noqa: E402

init_db()
ensure_demo_admin()
client = TestClient(app)


def test_health() -> None:
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert "uptime_seconds" in body


def test_ready() -> None:
    r = client.get("/ready")
    assert r.status_code == 200
    assert r.json()["status"] == "ready"


def test_admin_requires_auth() -> None:
    r = client.get("/api/v1/admin/dashboard")
    assert r.status_code == 401


def test_login_and_admin_dashboard() -> None:
    r = client.post(
        "/api/v1/auth/login",
        json={
            "email": "admin@demo.fieldproof.local",
            "password": "demo-admin-change-me",
        },
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert "access_token" in data
    assert "org_admin" in data["roles"]

    headers = {"Authorization": f"Bearer {data['access_token']}"}
    dash = client.get("/api/v1/admin/dashboard", headers=headers)
    assert dash.status_code == 200
    assert "kpis" in dash.json()


def test_me() -> None:
    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": "admin@demo.fieldproof.local",
            "password": "demo-admin-change-me",
        },
    )
    token = login.json()["access_token"]
    r = client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert r.status_code == 200
    assert r.json()["email"] == "admin@demo.fieldproof.local"
