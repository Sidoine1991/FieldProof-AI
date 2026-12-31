"""Password hashing + JWT.

Caller: routers/auth.py, deps.py. No prior security.py.
Schemas: JWT claims (sub, org_id, roles). User: « continu » Phase 1 auth.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from passlib.context import CryptContext

from app.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return pwd_context.verify(password, password_hash)


def create_access_token(claims: dict[str, Any]) -> str:
    # Called by routers/auth.py login. Writes JWT claims (exp/iss/aud).
    # OWASP FastAPI cheat sheet — explicit algorithms + required claims.
    # User: « fais les tet de securité et reparer notre solution au deploiemznt »
    payload = {
        **claims,
        "exp": datetime.now(timezone.utc)
        + timedelta(minutes=settings.jwt_expire_minutes),
        "iat": datetime.now(timezone.utc),
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
    }
    return jwt.encode(
        payload, settings.jwt_secret, algorithm=settings.jwt_algorithm
    )


def decode_access_token(token: str) -> dict[str, Any]:
    # Called by deps.get_current_user. Reads Authorization Bearer JWT.
    return jwt.decode(
        token,
        settings.jwt_secret,
        algorithms=[settings.jwt_algorithm],
        audience=settings.jwt_audience,
        issuer=settings.jwt_issuer,
        options={"require": ["exp", "iss", "aud"]},
    )
