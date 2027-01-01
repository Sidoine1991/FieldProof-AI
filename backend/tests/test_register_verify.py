"""Behaviour under test: register → OTP verify → login; reject unverified.
Module: app.routers.auth, app.mailer.
Existing tests: test_auth.py (demo login only). User: « CONTINU » register plan.
"""

from __future__ import annotations

import os
from pathlib import Path

_TEST_DB = Path(__file__).resolve().parent / "test_register_verify.db"
if _TEST_DB.exists():
    _TEST_DB.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB.as_posix()}"
os.environ["JWT_SECRET"] = "test-secret-register-verify-32chars!!"
os.environ["DEMO_ADMIN_EMAIL"] = "admin@demo.fieldproof.local"
os.environ["DEMO_ADMIN_PASSWORD"] = "demo-admin-change-me"
os.environ["BOOTSTRAP_DEMO_ADMIN"] = "false"
os.environ["APP_ENV"] = "test"
os.environ["EMAIL_USER"] = ""
os.environ["EMAIL_PASS"] = ""

from fastapi.testclient import TestClient  # noqa: E402

from app.config import reload_settings  # noqa: E402
from app.db import init_db, rebind_engine  # noqa: E402
from app.mailer import clear_last_dev_otp, get_last_dev_otp  # noqa: E402

reload_settings()
rebind_engine()

from app.main import app  # noqa: E402

init_db()
client = TestClient(app)

_REGISTER = {
    "first_name": "Amina",
    "last_name": "Kone",
    "address": "Cotonou, Akpakpa",
    "email": "amina.kone@example.com",
    "password": "SecurePass123!",
    "job_title": "Coordinatrice S&E",
    "organization_name": "ONG Horizon Test",
    "birth_year": 1990,
    "phone": "+22990000000",
    "country_code": "BJ",
}


def test_register_verify_login_flow() -> None:
    clear_last_dev_otp()
    r = client.post("/api/v1/auth/register", json=_REGISTER)
    assert r.status_code == 200, r.text
    assert r.json()["email"] == _REGISTER["email"]
    code = get_last_dev_otp()
    assert code and len(code) == 6

    denied = client.post(
        "/api/v1/auth/login",
        json={"email": _REGISTER["email"], "password": _REGISTER["password"]},
    )
    assert denied.status_code == 403

    v = client.post(
        "/api/v1/auth/verify-email",
        json={"email": _REGISTER["email"], "code": code},
    )
    assert v.status_code == 200, v.text
    assert v.json()["ok"] is True

    login = client.post(
        "/api/v1/auth/login",
        json={"email": _REGISTER["email"], "password": _REGISTER["password"]},
    )
    assert login.status_code == 200, login.text
    body = login.json()
    assert body["email"] == _REGISTER["email"]
    assert "access_token" in body
    assert "org_admin" in body["roles"]


def test_register_field_agent_role() -> None:
    clear_last_dev_otp()
    payload = {
        **_REGISTER,
        "email": "agent.terrain@example.com",
        "account_type": "field",
        "job_title": "Animateur",
    }
    r = client.post("/api/v1/auth/register", json=payload)
    assert r.status_code == 200, r.text
    code = get_last_dev_otp()
    assert code
    v = client.post(
        "/api/v1/auth/verify-email",
        json={"email": payload["email"], "code": code},
    )
    assert v.status_code == 200, v.text
    login = client.post(
        "/api/v1/auth/login",
        json={"email": payload["email"], "password": payload["password"]},
    )
    assert login.status_code == 200, login.text
    roles = login.json()["roles"]
    assert "field_agent" in roles
    assert "org_admin" not in roles


def test_bad_otp_rejected() -> None:
    clear_last_dev_otp()
    payload = {**_REGISTER, "email": "other.user@example.com"}
    r = client.post("/api/v1/auth/register", json=payload)
    assert r.status_code == 200, r.text
    bad = client.post(
        "/api/v1/auth/verify-email",
        json={"email": payload["email"], "code": "000000"},
    )
    assert bad.status_code == 400
