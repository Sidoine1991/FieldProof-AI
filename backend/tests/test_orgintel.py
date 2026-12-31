"""Behaviour under test: Organization Intelligence, donor deliverables, feedback.
Module: app.routers.orgintel, services.org_intelligence.
Existing tests: test_auth, test_finance, test_fielddata, test_phase4 (none for orgintel).
User: « oui vas » après décisions stratégiques 1.0.
"""

from __future__ import annotations

import os
from pathlib import Path

_TEST_DB = Path(__file__).resolve().parent / "test_orgintel.db"
if _TEST_DB.exists():
    _TEST_DB.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB.as_posix()}"
os.environ["JWT_SECRET"] = "test-secret-orgintel"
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


def test_organization_intelligence_eight_questions() -> None:
    h = _headers()
    r = client.get("/api/v1/organization-intelligence", headers=h)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["organization"]["id"] == ORG_ID
    qs = body["questions"]
    for key in (
        "q1_projects_funding",
        "q2_planned",
        "q3_realized",
        "q4_budget_execution",
        "q5_verified_evidence",
        "q6_results",
        "q7_risks",
        "q8_decisions_now",
    ):
        assert key in qs
        assert "summary" in qs[key]
    assert isinstance(qs["q8_decisions_now"]["recommended_actions"], list)
    assert len(body["donor_deliverables"]) >= 1
    assert body["community_feedback_open"] >= 1


def test_donor_deliverables_list_and_status() -> None:
    h = _headers()
    listed = client.get("/api/v1/donor-deliverables", headers=h)
    assert listed.status_code == 200
    items = listed.json()["items"]
    assert len(items) >= 1
    did = items[0]["id"]
    patched = client.patch(
        f"/api/v1/donor-deliverables/{did}",
        headers=h,
        json={"status": "submitted"},
    )
    assert patched.status_code == 200
    assert patched.json()["status"] == "submitted"


def test_community_feedback_create_and_resolve() -> None:
    h = _headers()
    created = client.post(
        "/api/v1/community-feedback",
        headers=h,
        json={
            "organization_id": ORG_ID,
            "locality": "Village test",
            "channel": "phone",
            "category": "quality",
            "sentiment": "positive",
            "message": "Les animateurs sont ponctuels (test).",
            "status": "open",
        },
    )
    assert created.status_code == 200, created.text
    fid = created.json()["id"]
    patched = client.patch(
        f"/api/v1/community-feedback/{fid}",
        headers=h,
        json={"status": "resolved"},
    )
    assert patched.status_code == 200
    listed = client.get("/api/v1/community-feedback", headers=h)
    assert listed.status_code == 200
    assert listed.json()["count"] >= 2
