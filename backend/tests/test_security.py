"""Security hardening tests — JWT iss/aud, headers, rate-limit, prod guards.

Module: app.security, app.middleware_security, app.config.assert_secure_runtime.
Called by: pytest. No prior test_security.py before this suite.
User: « fais les tet de securité et reparer notre solution au deploiemznt »
"""

from __future__ import annotations

import os
from pathlib import Path

_TEST_DB = Path(__file__).resolve().parent / "test_security.db"
if _TEST_DB.exists():
    _TEST_DB.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB.as_posix()}"
os.environ["JWT_SECRET"] = "test-secret-security-suite-32chars!"
os.environ["DEMO_ADMIN_EMAIL"] = "admin@demo.fieldproof.local"
os.environ["DEMO_ADMIN_PASSWORD"] = "demo-admin-change-me"
os.environ["APP_ENV"] = "test"
os.environ["LOGIN_RATE_LIMIT_PER_MIN"] = "5"
os.environ["TRUSTED_HOSTS"] = "localhost,127.0.0.1,testserver"
os.environ["BOOTSTRAP_DEMO_ADMIN"] = "true"

from fastapi.testclient import TestClient  # noqa: E402
import jwt  # noqa: E402
import pytest  # noqa: E402

from app.config import (  # noqa: E402
    DEFAULT_DEMO_PASSWORD,
    DEFAULT_JWT_SECRET,
    assert_secure_runtime,
    reload_settings,
    settings,
)
from app.db import init_db, rebind_engine  # noqa: E402
from app import middleware_security as ms  # noqa: E402
from app.security import create_access_token, decode_access_token  # noqa: E402

reload_settings()
rebind_engine()

from app.main import app  # noqa: E402
from app.routers.auth import ensure_demo_admin  # noqa: E402

init_db()
ensure_demo_admin()
client = TestClient(app)

_SEC_SECRET = "test-secret-security-suite-32chars!"


@pytest.fixture(autouse=True)
def _isolate_security_settings(monkeypatch: pytest.MonkeyPatch):
    """Re-apply security suite env each test (other modules mutate process env)."""
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("JWT_SECRET", _SEC_SECRET)
    monkeypatch.setenv("LOGIN_RATE_LIMIT_PER_MIN", "5")
    monkeypatch.setenv("DEMO_ADMIN_PASSWORD", "demo-admin-change-me")
    monkeypatch.setenv("BOOTSTRAP_DEMO_ADMIN", "true")
    monkeypatch.setenv("TRUSTED_HOSTS", "localhost,127.0.0.1,testserver")
    reload_settings()
    yield
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("JWT_SECRET", _SEC_SECRET)
    monkeypatch.setenv("LOGIN_RATE_LIMIT_PER_MIN", "5")
    monkeypatch.setenv("BOOTSTRAP_DEMO_ADMIN", "true")
    reload_settings()


def test_security_headers_on_health() -> None:
    r = client.get("/health")
    assert r.status_code == 200
    assert r.headers.get("X-Content-Type-Options") == "nosniff"
    assert r.headers.get("X-Frame-Options") == "DENY"
    assert r.headers.get("Referrer-Policy") == "no-referrer"
    assert "geolocation=(self)" in (r.headers.get("Permissions-Policy") or "")


def test_jwt_includes_iss_aud_and_rejects_tamper() -> None:
    secret = settings.jwt_secret
    issuer = settings.jwt_issuer
    audience = settings.jwt_audience
    algo = settings.jwt_algorithm
    token = create_access_token(
        {"sub": "user-1", "org_id": "org-1", "roles": ["org_admin"]}
    )
    claims = decode_access_token(token)
    assert claims["iss"] == issuer
    assert claims["aud"] == audience
    assert claims["sub"] == "user-1"

    bad = jwt.encode(
        {
            "sub": "user-1",
            "org_id": "org-1",
            "roles": ["org_admin"],
            "iss": "evil",
            "aud": audience,
            "exp": claims["exp"],
        },
        secret,
        algorithm=algo,
    )
    with pytest.raises(jwt.InvalidIssuerError):
        decode_access_token(bad)


def test_admin_rejects_forged_bearer_without_iss_aud() -> None:
    forged = jwt.encode(
        {"sub": "x", "org_id": "y", "roles": ["org_admin"]},
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    r = client.get(
        "/api/v1/admin/dashboard",
        headers={"Authorization": f"Bearer {forged}"},
    )
    assert r.status_code == 401


def test_login_rate_limit_helper() -> None:
    key = "sec-test-client:rate-isolated"
    ms._login_hits.pop(key, None)
    limit = max(1, int(settings.login_rate_limit_per_min))
    assert limit == 5
    allowed = 0
    blocked = False
    for _ in range(limit + 5):
        if ms.check_login_rate_limit(key):
            allowed += 1
        else:
            blocked = True
            break
    assert allowed == limit
    assert blocked is True


def test_assert_secure_runtime_blocks_prod_defaults(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("APP_ENV", "prod")
    monkeypatch.setenv("JWT_SECRET", DEFAULT_JWT_SECRET)
    monkeypatch.setenv("DEMO_ADMIN_PASSWORD", "not-default-but-ok-long")
    monkeypatch.setenv("BOOTSTRAP_DEMO_ADMIN", "false")
    reload_settings()
    with pytest.raises(RuntimeError, match="JWT_SECRET"):
        assert_secure_runtime()

    monkeypatch.setenv(
        "JWT_SECRET", "production-grade-secret-at-least-32-chars!!"
    )
    monkeypatch.setenv("DEMO_ADMIN_PASSWORD", DEFAULT_DEMO_PASSWORD)
    reload_settings()
    with pytest.raises(RuntimeError, match="DEMO_ADMIN_PASSWORD"):
        assert_secure_runtime()

    monkeypatch.setenv("DEMO_ADMIN_PASSWORD", "strong-prod-password-here")
    monkeypatch.setenv("BOOTSTRAP_DEMO_ADMIN", "true")
    reload_settings()
    with pytest.raises(RuntimeError, match="BOOTSTRAP_DEMO_ADMIN"):
        assert_secure_runtime()
