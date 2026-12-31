"""Behaviour under test: report workflow, alerts scan, 5 AI assistants.
Module: app.routers.intelligence, services.alerts_engine, services.assistants.
Existing tests: test_auth, test_finance, test_fielddata (none for phase4).
User: « CONINU » Phase 4.
"""

from __future__ import annotations

import os
from pathlib import Path

_TEST_DB = Path(__file__).resolve().parent / "test_phase4.db"
if _TEST_DB.exists():
    _TEST_DB.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB.as_posix()}"
os.environ["JWT_SECRET"] = "test-secret-phase4"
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


def test_report_workflow() -> None:
    h = _headers()
    gen = client.post(
        "/api/v1/admin/reports/generate",
        headers=h,
        json={
            "organization_id": ORG_ID,
            "report_type": "quarterly",
            "period_label": "2026-T1",
            "run_ai": True,
        },
    )
    assert gen.status_code == 200, gen.text
    rid = gen.json()["id"]

    t1 = client.post(
        f"/api/v1/reports/{rid}/transition",
        headers=h,
        json={"to_status": "in_review", "notes": "soumis"},
    )
    assert t1.status_code == 200, t1.text
    assert t1.json()["to_status"] == "in_review"

    t2 = client.post(
        f"/api/v1/reports/{rid}/transition",
        headers=h,
        json={"to_status": "approved"},
    )
    assert t2.status_code == 200

    bad = client.post(
        f"/api/v1/reports/{rid}/transition",
        headers=h,
        json={"to_status": "draft"},
    )
    assert bad.status_code == 400

    hist = client.get(f"/api/v1/reports/{rid}/approvals", headers=h)
    assert hist.status_code == 200
    assert hist.json()["count"] >= 2


def test_alerts_scan_and_ack() -> None:
    h = _headers()
    scan = client.post("/api/v1/alerts/scan", headers=h)
    assert scan.status_code == 200
    assert scan.json()["count"] >= 1
    items = client.get("/api/v1/alerts", headers=h).json()["items"]
    assert len(items) >= 1
    aid = items[0]["id"]
    ack = client.post(
        f"/api/v1/alerts/{aid}/ack",
        headers=h,
        json={"status": "acknowledged"},
    )
    assert ack.status_code == 200


def test_five_assistants() -> None:
    h = _headers()
    listed = client.get("/api/v1/ai/assistants", headers=h)
    assert listed.status_code == 200
    assert listed.json()["count"] == 5
    for key in [
        "project_analyst",
        "reporting_assistant",
        "risk_detection",
        "data_quality",
        "recommendation_engine",
    ]:
        r = client.post(
            f"/api/v1/ai/assistants/{key}/run",
            headers=h,
            json={
                "organization_id": ORG_ID,
                "period_label": "2026-T1",
                "query": "test",
            },
        )
        assert r.status_code == 200, r.text
        body = r.json()
        assert "sources" in body and "confidence" in body
        assert "disclaimer" in body
        assert "limits" in body
        assert body["confidence"] < 1.0
    runs = client.get("/api/v1/ai/runs", headers=h)
    assert runs.status_code == 200
    assert runs.json()["count"] >= 5


def test_intelligence_requires_auth() -> None:
    assert client.get("/api/v1/alerts").status_code == 401
    assert client.get("/api/v1/ai/assistants").status_code == 401
