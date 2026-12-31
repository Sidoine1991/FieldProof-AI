"""Behaviour under test: deliverable checklist, DQ anomalies, alerts scan.
Module: deliverable_checklist, orgintel, alerts_engine, assistants.data_quality.
Existing tests: test_orgintel, test_phase4 (none for checklist Phase 5).
User: « CONTINU » / « FAIS LE » Phase 5 P0.
"""

from __future__ import annotations

import os
from pathlib import Path

_TEST_DB = Path(__file__).resolve().parent / "test_phase5_p0.db"
if _TEST_DB.exists():
    _TEST_DB.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB.as_posix()}"
os.environ["JWT_SECRET"] = "test-secret-phase5"
os.environ["APP_ENV"] = "test"
os.environ["DEMO_ADMIN_EMAIL"] = "admin@demo.fieldproof.local"
os.environ["DEMO_ADMIN_PASSWORD"] = "demo-admin-change-me"

from fastapi.testclient import TestClient  # noqa: E402

from app.config import reload_settings  # noqa: E402
from app.db import init_db, rebind_engine  # noqa: E402

reload_settings()
rebind_engine()

from app.main import app  # noqa: E402
from app.routers.auth import ensure_demo_admin  # noqa: E402
from app.seed_demo import DELIVERABLE_A_ID, ORG_ID, seed  # noqa: E402

init_db()
seed()
ensure_demo_admin()
client = TestClient(app)


def _headers() -> dict:
    r = client.post(
        "/api/v1/auth/login",
        json={
            "email": "admin@demo.fieldproof.local",
            "password": "demo-admin-change-me",
        },
    )
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_deliverable_checklist() -> None:
    h = _headers()
    listed = client.get("/api/v1/donor-deliverables", headers=h)
    assert listed.status_code == 200
    items = listed.json()["items"]
    assert len(items) >= 1
    assert "checklist_missing" in items[0]

    check = client.get(
        f"/api/v1/donor-deliverables/{DELIVERABLE_A_ID}/checklist",
        headers=h,
    )
    assert check.status_code == 200, check.text
    body = check.json()
    assert body["count"] >= 2
    assert "items" in body


def test_add_requirement_and_dq_scan() -> None:
    h = _headers()
    added = client.post(
        f"/api/v1/donor-deliverables/{DELIVERABLE_A_ID}/requirements",
        headers=h,
        json={
            "requirement_key": "report_approved",
            "label": "Rapport approuvé",
            "min_count": 1,
        },
    )
    assert added.status_code == 200, added.text

    scan = client.post("/api/v1/alerts/scan", headers=h)
    assert scan.status_code == 200, scan.text
    body = scan.json()
    assert "data_quality" in body
    assert "activities_without_evidence" in body["data_quality"]

    dq = client.post(
        "/api/v1/ai/assistants/data_quality/run",
        headers=h,
        json={"organization_id": ORG_ID, "period_label": "2026-T1"},
    )
    assert dq.status_code == 200, dq.text
    assert "qualité" in dq.json()["answer"].lower()
