"""Behaviour under test: finance CRUD + summary + sync PTBA obligatoire.
Module: app.routers.finance, app.routers.sync.
Existing tests: test_auth.py, test_storage.py (none for finance).
User: « CONINU » Phase 2.
"""

from __future__ import annotations

import os
from pathlib import Path
from uuid import uuid4

_TEST_DB = Path(__file__).resolve().parent / "test_finance.db"
if _TEST_DB.exists():
    _TEST_DB.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB.as_posix()}"
os.environ["JWT_SECRET"] = "test-secret-finance"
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
from app.seed_demo import ORG_ID, PROJECT_ID, PTBA_ID, seed  # noqa: E402

init_db()
seed()  # org + PTBA + budget before ensure_demo_admin (which also needs org)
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


def test_finance_requires_auth() -> None:
    r = client.get("/api/v1/budgets")
    assert r.status_code == 401


def test_list_budgets_and_summary() -> None:
    headers = {"Authorization": f"Bearer {_token()}"}
    r = client.get("/api/v1/budgets", headers=headers)
    assert r.status_code == 200
    items = r.json()["items"]
    assert len(items) >= 1
    bid = items[0]["id"]
    s = client.get(f"/api/v1/budgets/{bid}/summary", headers=headers)
    assert s.status_code == 200
    body = s.json()
    assert "totals" in body
    assert body["totals"]["planned"] >= 0
    assert len(body["lines"]) >= 1


def test_execution_overview() -> None:
    headers = {"Authorization": f"Bearer {_token()}"}
    r = client.get("/api/v1/execution-overview", headers=headers)
    assert r.status_code == 200
    data = r.json()
    assert "budget_planned" in data
    assert "payments_paid" in data


def test_create_commitment_expense_payment() -> None:
    headers = {"Authorization": f"Bearer {_token()}"}
    budgets = client.get("/api/v1/budgets", headers=headers).json()["items"]
    summary = client.get(
        f"/api/v1/budgets/{budgets[0]['id']}/summary", headers=headers
    ).json()
    line_id = summary["lines"][0]["id"]

    c = client.post(
        "/api/v1/commitments",
        headers=headers,
        json={
            "organization_id": ORG_ID,
            "budget_line_id": line_id,
            "title": "Test engagement",
            "amount": 1000,
            "currency": "XOF",
        },
    )
    assert c.status_code == 201, c.text
    cid = c.json()["id"]

    e = client.post(
        "/api/v1/expenses",
        headers=headers,
        json={
            "organization_id": ORG_ID,
            "budget_line_id": line_id,
            "commitment_id": cid,
            "title": "Test dépense",
            "amount": 400,
        },
    )
    assert e.status_code == 201, e.text
    eid = e.json()["id"]

    p = client.post(
        "/api/v1/payments",
        headers=headers,
        json={
            "organization_id": ORG_ID,
            "expense_id": eid,
            "commitment_id": cid,
            "amount": 400,
        },
    )
    assert p.status_code == 201, p.text


def _headers() -> dict:
    return {"Authorization": f"Bearer {_token()}"}


def test_sync_requires_valid_ptba() -> None:
    headers = _headers()
    unauth = client.post(
        "/api/v1/sync/activities",
        json={
            "operation_id": str(uuid4()),
            "activity_id": str(uuid4()),
            "organization_id": ORG_ID,
            "project_id": PROJECT_ID,
            "ptba_node_id": str(uuid4()),
            "title": "Sans auth",
            "activity_date": "2026-03-01T10:00:00Z",
            "client_created_at": "2026-03-01T10:00:00Z",
            "device_id": "test-device",
        },
    )
    assert unauth.status_code in (401, 403)

    nodes = client.get(f"/api/v1/ptbas/{PTBA_ID}/nodes", headers=headers)
    assert nodes.status_code == 200
    activity_nodes = [
        n for n in nodes.json()["items"] if n.get("level_key") == "activity"
    ]
    assert activity_nodes
    ptba_node_id = activity_nodes[0]["id"]

    bad = client.post(
        "/api/v1/sync/activities",
        headers=headers,
        json={
            "operation_id": str(uuid4()),
            "activity_id": str(uuid4()),
            "organization_id": ORG_ID,
            "project_id": PROJECT_ID,
            "ptba_node_id": str(uuid4()),
            "title": "Sans PTBA valide",
            "activity_date": "2026-03-01T10:00:00Z",
            "client_created_at": "2026-03-01T10:00:00Z",
            "device_id": "test-device",
        },
    )
    assert bad.status_code == 400

    ok = client.post(
        "/api/v1/sync/activities",
        headers=headers,
        json={
            "operation_id": str(uuid4()),
            "activity_id": str(uuid4()),
            "organization_id": ORG_ID,
            "project_id": PROJECT_ID,
            "ptba_node_id": ptba_node_id,
            "title": "Avec PTBA",
            "activity_date": "2026-03-01T10:00:00Z",
            "client_created_at": "2026-03-01T10:00:00Z",
            "device_id": "test-device",
        },
    )
    assert ok.status_code == 200, ok.text
    assert ok.json()["status"] == "synced"
