"""Tests for auth hardening, tenant isolation, procurement (PPM), and audit trail."""

from __future__ import annotations

import os
from pathlib import Path
from uuid import uuid4

_TEST_DB = Path(__file__).resolve().parent / "test_gov_proc.db"
if _TEST_DB.exists():
    _TEST_DB.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB.as_posix()}"
os.environ["JWT_SECRET"] = "test-secret-gov-proc-suite-32chars!"
os.environ["APP_ENV"] = "test"
os.environ["LOGIN_RATE_LIMIT_PER_MIN"] = "100"
os.environ["BOOTSTRAP_DEMO_ADMIN"] = "true"
os.environ["DEMO_ADMIN_EMAIL"] = "admin@demo.fieldproof.local"
os.environ["DEMO_ADMIN_PASSWORD"] = "demo-admin-change-me"

from fastapi.testclient import TestClient  # noqa: E402

from app import db  # noqa: E402
from app.config import reload_settings  # noqa: E402
from app.db import init_db, rebind_engine  # noqa: E402
from app.security import create_access_token, hash_password  # noqa: E402

reload_settings()
rebind_engine()

from app.main import app  # noqa: E402
from app.routers.auth import ensure_demo_admin  # noqa: E402

init_db()
ensure_demo_admin()
client = TestClient(app)


def _create_org_and_admin(code: str, email: str) -> tuple[str, dict[str, str]]:
    org_id = str(uuid4())
    user_id = str(uuid4())
    db.execute(
        "INSERT INTO organizations (id, code, name, org_type, country_code) "
        "VALUES (:id, :code, :name, 'cooperative', 'BJ')",
        {"id": org_id, "code": code, "name": f"Org {code}"},
    )
    db.execute(
        "INSERT INTO users (id, email, full_name, password_hash, email_verified_at, is_active) "
        "VALUES (:id, :email, :name, :pw, CURRENT_TIMESTAMP, 1)",
        {
            "id": user_id,
            "email": email,
            "name": f"Admin {code}",
            "pw": hash_password("StrongPass123!"),
        },
    )
    db.execute(
        "INSERT INTO memberships (id, user_id, organization_id, roles_json, is_active) "
        "VALUES (:id, :uid, :org, '[\"org_admin\"]', 1)",
        {"id": str(uuid4()), "uid": user_id, "org": org_id},
    )
    token = create_access_token(
        {"sub": user_id, "org_id": org_id, "roles": ["org_admin"]}
    )
    return org_id, {"Authorization": f"Bearer {token}"}


def test_core_routes_require_authentication() -> None:
    protected = [
        "/api/v1/organizations",
        "/api/v1/donors",
        "/api/v1/conventions",
        "/api/v1/projects",
        "/api/v1/frameworks",
        "/api/v1/indicators",
        "/api/v1/ptbas",
        "/api/v1/reports",
        "/api/v1/procurement",
        "/api/v1/procurement/summary",
        "/api/v1/governance/audit-log",
        "/api/v1/governance/security-posture",
    ]
    for path in protected:
        r = client.get(path)
        assert r.status_code == 401, f"{path} returned {r.status_code}"


def test_procurement_crud_audit_and_tenant_isolation() -> None:
    org_a, hdr_a = _create_org_and_admin("COOP-A", "a@coop.local")
    _org_b, hdr_b = _create_org_and_admin("COOP-B", "b@coop.local")

    # Create procurement item in Org A
    r = client.post(
        "/api/v1/procurement",
        headers=hdr_a,
        json={
            "code": "PPM-2027-01",
            "title": "Kits de séchage anacarde",
            "category": "goods",
            "method": "AOO",
            "estimated_amount": 5000000,
            "awarded_amount": 4750000,
            "currency": "XOF",
            "donor_ano_required": True,
            "status": "evaluating",
            "target_date": "2027-03-15",
            "manual_ref": "Manuel BM §4.1",
        },
    )
    assert r.status_code == 201, r.text
    item_id = r.json()["id"]
    assert r.json()["donor_ano_status"] == "pending"

    # Org A summary
    s = client.get("/api/v1/procurement/summary", headers=hdr_a)
    assert s.status_code == 200
    body = s.json()
    assert body["total_count"] == 1
    assert body["planned_total"] == 5000000.0
    assert body["awarded_total"] == 4750000.0
    assert body["savings_total"] == 250000.0
    assert body["ano_pending_count"] == 1

    # Org B MUST NOT see Org A's procurement item
    lb = client.get("/api/v1/procurement", headers=hdr_b)
    assert lb.status_code == 200
    assert lb.json()["count"] == 0

    # Org B cannot mutate or delete Org A's item
    pb = client.patch(
        f"/api/v1/procurement/{item_id}",
        headers=hdr_b,
        json={"status": "cancelled"},
    )
    assert pb.status_code == 404

    # Org A updates item & grants ANO
    pa = client.patch(
        f"/api/v1/procurement/{item_id}",
        headers=hdr_a,
        json={"donor_ano_status": "granted", "status": "awarded"},
    )
    assert pa.status_code == 200

    # CSV export
    exp = client.get("/api/v1/procurement/export", headers=hdr_a)
    assert exp.status_code == 200
    assert "PPM-2027-01" in exp.text

    # Audit log captures procurement lifecycle & is isolated from Org B
    audit_a = client.get("/api/v1/governance/audit-log", headers=hdr_a)
    assert audit_a.status_code == 200
    actions_a = [it["action"] for it in audit_a.json()["items"]]
    assert "procurement.create" in actions_a
    assert "procurement.update" in actions_a
    assert "procurement.export_csv" in actions_a

    audit_b = client.get("/api/v1/governance/audit-log", headers=hdr_b)
    assert audit_b.status_code == 200
    assert audit_b.json()["count"] == 0

    # Audit CSV export
    audit_csv = client.get("/api/v1/governance/audit-log/export", headers=hdr_a)
    assert audit_csv.status_code == 200
    assert "procurement.create" in audit_csv.text

    # Security posture + RBAC matrix
    posture = client.get("/api/v1/governance/security-posture", headers=hdr_a)
    assert posture.status_code == 200
    assert posture.json()["metrics"]["audit_events_count"] >= 4
    rbac = client.get("/api/v1/governance/rbac-matrix", headers=hdr_a)
    assert rbac.status_code == 200
    assert rbac.json()["items"]

    # Tenant isolation on catalog project
    pr = client.post(
        "/api/v1/projects",
        headers=hdr_a,
        json={
            "organization_id": org_a,
            "code": "PRJ-CACAO-27",
            "title": "Qualité Cacao",
        },
    )
    assert pr.status_code == 201
    assert client.get("/api/v1/projects", headers=hdr_a).json()["count"] == 1
    assert client.get("/api/v1/projects", headers=hdr_b).json()["count"] == 0

    # Cleanup
    da = client.delete(f"/api/v1/procurement/{item_id}", headers=hdr_a)
    assert da.status_code == 200
