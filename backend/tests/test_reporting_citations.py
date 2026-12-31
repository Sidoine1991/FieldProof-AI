"""Behaviour under test: report_ai citations + reporting_assistant draft.
Module: app.services.report_ai, app.services.assistants.
Existing tests: test_phase4 (assistant smoke only — no citations asserts).
User: « OK fais le mais deja je veux que u utilises nos conventions… » / « Continu »
"""

from __future__ import annotations

import os
from pathlib import Path

_TEST_DB = Path(__file__).resolve().parent / "test_reporting_citations.db"
if _TEST_DB.exists():
    _TEST_DB.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB.as_posix()}"
os.environ["JWT_SECRET"] = "test-secret-reporting"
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
from app.services import report_ai  # noqa: E402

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


def test_build_citations_shapes() -> None:
    cites = report_ai.build_citations(
        activities=[{"id": "a1", "title": "CEP suivi", "ptba_node_id": "n1"}],
        evidences=[
            {
                "id": "e1",
                "file_name": "photo.jpg",
                "activity_id": "a1",
                "review_status": "validated",
            }
        ],
        indicator_snapshot=[
            {
                "indicator_id": "i1",
                "code": "IND-CEP",
                "name": "CEP",
                "actual": 27,
                "target": 30,
                "period_label": "2026-T1",
            }
        ],
    )
    kinds = {c["kind"] for c in cites}
    assert "evidence" in kinds and "indicator" in kinds and "activity" in kinds
    assert all(c.get("cite_id") and c.get("ref_id") for c in cites)


def test_enrich_includes_citations() -> None:
    body = report_ai.enrich_report_payload(
        activities=[
            {"id": "a1", "title": "Formation", "activity_date": "2026-02-01"}
        ],
        evidences=[{"id": "e1", "file_name": "p.jpg", "activity_id": "a1"}],
        indicator_rows=[
            {
                "id": "i1",
                "code": "IND-01",
                "name": "Prod",
                "target_value": 100,
                "actual_value": 40,
                "period_label": "2026-T1",
            }
        ],
        report_meta={
            "organization_id": ORG_ID,
            "report_type": "quarterly",
            "period_label": "2026-T1",
        },
    )
    assert body["version"] == 2
    assert len(body["citations"]) >= 3
    assert any(s.get("citation_ids") for s in body["sections"])


def test_reporting_assistant_returns_citations() -> None:
    h = _headers()
    r = client.post(
        "/api/v1/ai/assistants/reporting_assistant/run",
        headers=h,
        json={"organization_id": ORG_ID, "period_label": "2026-T1"},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert "citations" in body
    assert isinstance(body["citations"], list)
    assert body["confidence"] < 1.0
    assert "draft_sections" in body


def test_generate_report_payload_has_citations() -> None:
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
    payload = gen.json()["payload"]
    assert "citations" in payload
    assert payload.get("version") == 2
