"""Login / me / bootstrap demo admin.

Caller: main.py include_router(auth.router, prefix=/api/v1/auth).
No prior auth router. Tables: users, memberships. User: « continu » Phase 1.
"""

from __future__ import annotations

import json
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from app import db
from app.config import settings
from app.deps import AuthUser, get_current_user
from app.middleware_security import check_login_rate_limit, rate_limit_response
from app.security import create_access_token, hash_password, verify_password

router = APIRouter(tags=["auth"])

DEMO_ORG_ID = "00000000-0000-4000-8000-000000000001"


class LoginIn(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=6)
    organization_id: str | None = None


class LoginOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    email: str
    full_name: str
    organization_id: str
    roles: list[str]


def ensure_demo_admin() -> None:
    existing = db.fetch_one(
        "SELECT id FROM users WHERE email = :e",
        {"e": settings.demo_admin_email},
    )
    if existing:
        return

    org = db.fetch_one(
        "SELECT id FROM organizations WHERE id = :id", {"id": DEMO_ORG_ID}
    )
    if not org:
        db.execute(
            """
            INSERT INTO organizations (id, code, name, org_type, country_code)
            VALUES (:id, 'DEMO-ONG', 'ONG Démo Horizon Vert', 'ngo', 'BJ')
            """,
            {"id": DEMO_ORG_ID},
        )

    uid = str(uuid4())
    db.execute(
        """
        INSERT INTO users (id, email, full_name, password_hash, is_active)
        VALUES (:id, :email, :name, :ph, 1)
        """,
        {
            "id": uid,
            "email": settings.demo_admin_email,
            "name": "Admin Démo",
            "ph": hash_password(settings.demo_admin_password),
        },
    )
    db.execute(
        """
        INSERT INTO memberships (id, user_id, organization_id, roles_json, is_active)
        VALUES (:id, :uid, :org, :roles, 1)
        """,
        {
            "id": str(uuid4()),
            "uid": uid,
            "org": DEMO_ORG_ID,
            "roles": json.dumps(
                ["org_admin", "se_coord", "finance", "director"]
            ),
        },
    )


def sync_demo_admin_password_if_needed() -> None:
    """Boot-only: align demo admin hash with DEMO_ADMIN_PASSWORD when verify fails.

    Sandbox (`app_env=demo`) only. Not called from the login path.
    """
    if (settings.app_env or "").lower() != "demo" or not settings.bootstrap_demo_admin:
        return
    existing = db.fetch_one(
        "SELECT id, password_hash FROM users WHERE email = :e",
        {"e": settings.demo_admin_email},
    )
    if not existing:
        return
    try:
        if verify_password(settings.demo_admin_password, existing["password_hash"]):
            return
    except Exception:  # noqa: BLE001 — broken hash/backend still needs reset
        pass
    db.execute(
        "UPDATE users SET password_hash = :ph WHERE id = :id",
        {
            "ph": hash_password(settings.demo_admin_password),
            "id": existing["id"],
        },
    )


@router.post("/login", response_model=LoginOut)
def login(payload: LoginIn, request: Request) -> LoginOut:
    # Rate-limit brute force (OWASP) — in-memory OK for single-worker deploy.
    client = request.client.host if request.client else "unknown"
    if not check_login_rate_limit(f"{client}:{payload.email.lower().strip()}"):
        return rate_limit_response()  # type: ignore[return-value]
    ensure_demo_admin()
    user = db.fetch_one(
        "SELECT id, email, full_name, password_hash, is_active FROM users "
        "WHERE email = :e",
        {"e": payload.email.lower().strip()},
    )
    if not user or not user.get("is_active"):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    memberships = db.fetch_all(
        """
        SELECT organization_id, roles_json FROM memberships
        WHERE user_id = :uid AND is_active = 1
        """,
        {"uid": user["id"]},
    )
    if not memberships:
        raise HTTPException(status_code=403, detail="No organization membership")

    chosen = None
    if payload.organization_id:
        for m in memberships:
            if m["organization_id"] == payload.organization_id:
                chosen = m
                break
        if not chosen:
            raise HTTPException(
                status_code=403, detail="Not a member of that org"
            )
    else:
        chosen = memberships[0]

    roles = json.loads(chosen["roles_json"] or "[]")
    token = create_access_token(
        {
            "sub": user["id"],
            "org_id": chosen["organization_id"],
            "roles": roles,
            "email": user["email"],
        }
    )
    return LoginOut(
        access_token=token,
        user_id=user["id"],
        email=user["email"],
        full_name=user["full_name"],
        organization_id=chosen["organization_id"],
        roles=list(roles),
    )


@router.get("/me")
def me(user: Annotated[AuthUser, Depends(get_current_user)]) -> dict:
    return {
        "user_id": user.user_id,
        "email": user.email,
        "full_name": user.full_name,
        "organization_id": user.organization_id,
        "roles": user.roles,
    }
