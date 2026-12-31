"""FastAPI auth dependencies.

Caller: routers/admin.py (require_admin), routers/auth.py (/me).
No prior deps.py. Reads users/memberships tables. User: « continu » Phase 1.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app import db
from app.security import decode_access_token

bearer = HTTPBearer(auto_error=False)

ADMIN_ROLES = {
    "org_admin",
    "director",
    "se_coord",
    "project_lead",
    "finance",
}


@dataclass
class AuthUser:
    user_id: str
    email: str
    full_name: str
    organization_id: str
    roles: list[str]

    def has_any(self, *needed: str) -> bool:
        return bool(set(self.roles) & set(needed))


def get_current_user(
    creds: Annotated[
        HTTPAuthorizationCredentials | None, Depends(bearer)
    ] = None,
) -> AuthUser:
    if creds is None or not creds.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )
    try:
        payload = decode_access_token(creds.credentials)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        ) from None

    user_id = str(payload.get("sub") or "")
    org_id = str(payload.get("org_id") or "")
    if not user_id or not org_id:
        raise HTTPException(status_code=401, detail="Invalid token claims")

    user = db.fetch_one(
        "SELECT id, email, full_name, is_active FROM users WHERE id = :id",
        {"id": user_id},
    )
    if not user or not user.get("is_active"):
        raise HTTPException(status_code=401, detail="User inactive or missing")

    membership = db.fetch_one(
        """
        SELECT roles_json FROM memberships
        WHERE user_id = :uid AND organization_id = :org AND is_active = 1
        """,
        {"uid": user_id, "org": org_id},
    )
    if not membership:
        raise HTTPException(
            status_code=403, detail="No membership for organization"
        )

    roles = json.loads(membership["roles_json"] or "[]")
    return AuthUser(
        user_id=user_id,
        email=user["email"],
        full_name=user["full_name"],
        organization_id=org_id,
        roles=list(roles),
    )


def require_admin(
    user: Annotated[AuthUser, Depends(get_current_user)],
) -> AuthUser:
    if not user.has_any(*ADMIN_ROLES):
        raise HTTPException(
            status_code=403,
            detail="Admin role required",
        )
    return user
