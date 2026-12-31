"""Behaviour under test: beneficiaries, attendance, forms, indicator compute.
Module: app.routers.fielddata, app.services.indicators_compute.
Existing tests: test_auth.py, test_storage.py, test_finance.py (none for fielddata).
User: « OK CONINU » Phase 3.
"""

from __future__ import annotations

import os
from pathlib import Path

_TEST_DB = Path(__file__).resolve().parent / "test_fielddata.db"
if _TEST_DB.exists():
    _TEST_DB.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB.as_posix()}"
os.environ["JWT_SECRET"] = "test-secret-field"
os.environ["DEMO_ADMIN_EMAIL"] = "admin@demo.fieldproof.local"
os.environ["DEMO_ADMIN_PASSWORD"] = "demo-admin-change-me"
os.environ["APP_ENV"] = "test"

from fastapi.testclient import TestClient  # noqa: E402

from app.config import reload_settings  # noqa: E402
from app.db import init_db, rebind_engine  # noqa: E402

reload_settings()
rebind_engine()

from app.main import app  # noqa: E402
from app.routers.auth import ensure_demo_admin  # noqa: E402
from app.seed_demo import ORG_ID, seed  # noqa: E402

init_db()
seed()
ensure_demo_admin()
client = TestClient(app)


def _token() -> str:
    r = client.post(
        "/api/v1/auth/login",
        json={
            "email": "admin@demo.fieldproof.local",
            "password": "demo-admin-change-me",
        },
    )
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def test_beneficiaries_list() -> None:
    headers = {"Authorization": f"Bearer {_token()}"}
    r = client.get("/api/v1/beneficiaries", headers=headers)
    assert r.status_code == 200
    assert r.json()["count"] >= 2


def test_attendance_and_forms() -> None:
    headers = {"Authorization": f"Bearer {_token()}"}
    a = client.get("/api/v1/attendance", headers=headers)
    assert a.status_code == 200
    assert a.json()["count"] >= 2
    f = client.get("/api/v1/form-templates", headers=headers)
    assert f.status_code == 200
    assert f.json()["count"] >= 1


def test_compute_indicators() -> None:
    headers = {"Authorization": f"Bearer {_token()}"}
    r = client.post(
        "/api/v1/indicators/compute",
        headers=headers,
        json={"organization_id": ORG_ID, "period_label": "2026-T1"},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["count"] >= 1
    assert body["inputs"]["beneficiaries_reached"] >= 2
    r2 = client.post(
        "/api/v1/indicators/compute",
        headers=headers,
        json={"organization_id": ORG_ID, "period_label": "2026-T1"},
    )
    assert r2.status_code == 200
    assert r2.json()["count"] >= 1


def test_fielddata_requires_auth() -> None:
    assert client.get("/api/v1/beneficiaries").status_code == 401
    assert (
        client.post(
            "/api/v1/indicators/compute",
            json={"organization_id": ORG_ID, "period_label": "2026-T1"},
        ).status_code
        == 401
    )
