"""Login / register / email verify / optional demo bootstrap.

Caller: main.py include_router(auth.router, prefix=/api/v1/auth).
Tables: users, memberships, organizations, email_verification_codes.
User: « CONTINU » execute plan register + OTP email.
"""

from __future__ import annotations

import hashlib
import json
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from pydantic import BaseModel, Field, field_validator

from app import db
from app.config import settings
from app.deps import AuthUser, get_current_user
from app.mailer import (
    confirm_supabase_access_token,
    send_verification_email,
    uses_supabase_otp,
    verify_supabase_otp,
)
from app.middleware_security import check_login_rate_limit, rate_limit_response
from app.security import create_access_token, hash_password, verify_password


def _send_otp_safe(*, to_email: str, code: str, full_name: str) -> None:
    """Background send — never block the HTTP response on provider latency."""
    try:
        send_verification_email(
            to_email=to_email, code=code, full_name=full_name
        )
    except Exception as exc:  # noqa: BLE001
        print(f"WARNING: OTP email failed for {to_email}: {exc}")


def _queue_or_send_otp(
    background_tasks: BackgroundTasks,
    *,
    to_email: str,
    code: str,
    full_name: str,
) -> None:
    """Supabase OTP is HTTPS/fast — send sync so rate-limit errors surface in logs early.

    SMTP stays in background to avoid register timeouts.
    """
    if uses_supabase_otp():
        _send_otp_safe(to_email=to_email, code=code, full_name=full_name)
        return
    background_tasks.add_task(
        _send_otp_safe,
        to_email=to_email,
        code=code,
        full_name=full_name,
    )

router = APIRouter(tags=["auth"])

DEMO_ORG_ID = "00000000-0000-4000-8000-000000000001"
_COUNTRY_RE = re.compile(r"^[A-Z]{2}$")
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _normalize_email(v: str) -> str:
    email = v.strip().lower()
    if not _EMAIL_RE.match(email):
        raise ValueError("email invalide")
    return email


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


class RegisterIn(BaseModel):
    first_name: str = Field(min_length=1, max_length=128)
    last_name: str = Field(min_length=1, max_length=128)
    address: str = Field(min_length=3, max_length=500)
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    job_title: str = Field(min_length=1, max_length=255)
    organization_name: str = Field(min_length=2, max_length=255)
    birth_year: int = Field(ge=1920, le=2015)
    phone: str = Field(min_length=6, max_length=64)
    country_code: str = Field(min_length=2, max_length=2)
    # admin = Espace Admin (org_admin); field = Espace Terrain (field_agent)
    account_type: str = Field(default="admin", min_length=4, max_length=16)

    @field_validator("country_code")
    @classmethod
    def upper_country(cls, v: str) -> str:
        code = v.strip().upper()
        if not _COUNTRY_RE.match(code):
            raise ValueError("country_code must be ISO alpha-2")
        return code

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return _normalize_email(v)

    @field_validator("account_type")
    @classmethod
    def normalize_account_type(cls, v: str) -> str:
        raw = (v or "admin").strip().lower()
        if raw in ("admin", "org_admin", "responsable"):
            return "admin"
        if raw in ("field", "field_agent", "terrain", "agent"):
            return "field"
        raise ValueError("account_type must be admin or field")


class RegisterOut(BaseModel):
    email: str
    message: str


class VerifyEmailIn(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    code: str = Field(min_length=6, max_length=6)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return _normalize_email(v)

    @field_validator("code")
    @classmethod
    def digits_only(cls, v: str) -> str:
        code = v.strip()
        if not code.isdigit() or len(code) != 6:
            raise ValueError("code must be 6 digits")
        return code


class ConfirmSupabaseIn(BaseModel):
    access_token: str = Field(min_length=20, max_length=4000)


class ResendCodeIn(BaseModel):
    email: str = Field(min_length=5, max_length=255)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return _normalize_email(v)


def _otp_hash(code: str) -> str:
    material = f"{settings.jwt_secret}:{code}".encode()
    return hashlib.sha256(material).hexdigest()


def _org_code_from_name(name: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9]+", "-", name.strip().upper()).strip("-")
    slug = (slug or "ORG")[:24]
    return f"{slug}-{secrets.token_hex(2).upper()}"


def _issue_otp(user_id: str) -> str:
    code = f"{secrets.randbelow(1_000_000):06d}"
    expires = datetime.now(timezone.utc) + timedelta(
        minutes=max(5, int(settings.email_otp_ttl_minutes))
    )
    db.execute(
        """
        UPDATE email_verification_codes
        SET consumed_at = CURRENT_TIMESTAMP
        WHERE user_id = :uid AND consumed_at IS NULL
        """,
        {"uid": user_id},
    )
    db.execute(
        """
        INSERT INTO email_verification_codes
            (id, user_id, code_hash, expires_at)
        VALUES (:id, :uid, :ch, :exp)
        """,
        {
            "id": str(uuid4()),
            "uid": user_id,
            "ch": _otp_hash(code),
            "exp": expires.replace(tzinfo=None),
        },
    )
    return code


def ensure_demo_admin() -> None:
    if not settings.bootstrap_demo_admin:
        return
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
        INSERT INTO users (
            id, email, full_name, password_hash, is_active, email_verified_at
        )
        VALUES (:id, :email, :name, :ph, 1, CURRENT_TIMESTAMP)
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
    """Boot-only: align demo admin hash with DEMO_ADMIN_PASSWORD when verify fails."""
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
    except Exception:  # noqa: BLE001
        pass
    db.execute(
        "UPDATE users SET password_hash = :ph WHERE id = :id",
        {
            "ph": hash_password(settings.demo_admin_password),
            "id": existing["id"],
        },
    )


@router.post("/register", response_model=RegisterOut)
def register(
    payload: RegisterIn,
    request: Request,
    background_tasks: BackgroundTasks,
) -> RegisterOut:
    client = request.client.host if request.client else "unknown"
    if not check_login_rate_limit(f"reg:{client}:{payload.email}"):
        return rate_limit_response()  # type: ignore[return-value]

    existing = db.fetch_one(
        "SELECT id, email_verified_at FROM users WHERE email = :e",
        {"e": payload.email},
    )
    if existing and existing.get("email_verified_at"):
        # Anti-enumeration: same message as success path intent
        raise HTTPException(
            status_code=400,
            detail="Impossible de créer ce compte. Connectez-vous ou réessayez.",
        )
    if existing and not existing.get("email_verified_at"):
        # Re-issue OTP for pending signup
        full_name = f"{payload.first_name} {payload.last_name}".strip()
        code = "000000" if uses_supabase_otp() else _issue_otp(existing["id"])
        _queue_or_send_otp(
            background_tasks,
            to_email=payload.email,
            code=code,
            full_name=full_name,
        )
        return RegisterOut(
            email=payload.email,
            message="Un code de vérification a été renvoyé à votre adresse email.",
        )

    org_id = str(uuid4())
    uid = str(uuid4())
    full_name = f"{payload.first_name} {payload.last_name}".strip()
    db.execute(
        """
        INSERT INTO organizations (id, code, name, org_type, country_code)
        VALUES (:id, :code, :name, 'ngo', :cc)
        """,
        {
            "id": org_id,
            "code": _org_code_from_name(payload.organization_name),
            "name": payload.organization_name.strip(),
            "cc": payload.country_code,
        },
    )
    db.execute(
        """
        INSERT INTO users (
            id, email, full_name, first_name, last_name, address, job_title,
            birth_year, phone, country_code, password_hash, is_active,
            email_verified_at
        )
        VALUES (
            :id, :email, :full_name, :fn, :ln, :addr, :job,
            :by, :phone, :cc, :ph, 0, NULL
        )
        """,
        {
            "id": uid,
            "email": payload.email,
            "full_name": full_name,
            "fn": payload.first_name.strip(),
            "ln": payload.last_name.strip(),
            "addr": payload.address.strip(),
            "job": payload.job_title.strip(),
            "by": payload.birth_year,
            "phone": payload.phone.strip(),
            "cc": payload.country_code,
            "ph": hash_password(payload.password),
        },
    )
    roles = (
        ["org_admin", "se_coord"]
        if payload.account_type == "admin"
        else ["field_agent"]
    )
    db.execute(
        """
        INSERT INTO memberships (id, user_id, organization_id, roles_json, is_active)
        VALUES (:id, :uid, :org, :roles, 1)
        """,
        {
            "id": str(uuid4()),
            "uid": uid,
            "org": org_id,
            "roles": json.dumps(roles),
        },
    )
    code = "000000" if uses_supabase_otp() else _issue_otp(uid)
    _queue_or_send_otp(
        background_tasks,
        to_email=payload.email,
        code=code,
        full_name=full_name,
    )
    return RegisterOut(
        email=payload.email,
        message="Inscription enregistrée. Vérifiez votre email pour le code.",
    )


def _mark_email_verified(user_id: str) -> None:
    db.execute(
        """
        UPDATE email_verification_codes
        SET consumed_at = CURRENT_TIMESTAMP
        WHERE user_id = :uid AND consumed_at IS NULL
        """,
        {"uid": user_id},
    )
    db.execute(
        """
        UPDATE users
        SET email_verified_at = CURRENT_TIMESTAMP, is_active = 1
        WHERE id = :id
        """,
        {"id": user_id},
    )


@router.post("/verify-email")
def verify_email(payload: VerifyEmailIn, request: Request) -> dict:
    client = request.client.host if request.client else "unknown"
    if not check_login_rate_limit(f"ver:{client}:{payload.email}"):
        return rate_limit_response()  # type: ignore[return-value]

    user = db.fetch_one(
        "SELECT id, email_verified_at FROM users WHERE email = :e",
        {"e": payload.email},
    )
    if not user:
        raise HTTPException(status_code=400, detail="Code invalide ou expiré")
    if user.get("email_verified_at"):
        return {"ok": True, "message": "Email déjà vérifié. Vous pouvez vous connecter."}

    if uses_supabase_otp():
        if not verify_supabase_otp(email=payload.email, code=payload.code):
            raise HTTPException(status_code=400, detail="Code invalide ou expiré")
        _mark_email_verified(user["id"])
        return {"ok": True, "message": "Email vérifié. Vous pouvez vous connecter."}

    row = db.fetch_one(
        """
        SELECT id, code_hash, expires_at FROM email_verification_codes
        WHERE user_id = :uid AND consumed_at IS NULL
        ORDER BY created_at DESC
        """,
        {"uid": user["id"]},
    )
    if not row:
        raise HTTPException(status_code=400, detail="Code invalide ou expiré")

    exp = row["expires_at"]
    if isinstance(exp, str):
        exp = datetime.fromisoformat(exp.replace("Z", ""))
    if getattr(exp, "tzinfo", None) is not None:
        exp = exp.replace(tzinfo=None)
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if exp < now:
        raise HTTPException(status_code=400, detail="Code invalide ou expiré")
    if row["code_hash"] != _otp_hash(payload.code):
        raise HTTPException(status_code=400, detail="Code invalide ou expiré")

    _mark_email_verified(user["id"])
    return {"ok": True, "message": "Email vérifié. Vous pouvez vous connecter."}


@router.post("/confirm-supabase")
def confirm_supabase(payload: ConfirmSupabaseIn, request: Request) -> dict:
    """Activate FieldProof user after Supabase signup magic-link redirect."""
    client = request.client.host if request.client else "unknown"
    if not check_login_rate_limit(f"csb:{client}"):
        return rate_limit_response()  # type: ignore[return-value]

    email = confirm_supabase_access_token(access_token=payload.access_token)
    if not email:
        raise HTTPException(
            status_code=400,
            detail="Lien de confirmation invalide ou expiré",
        )
    user = db.fetch_one(
        "SELECT id, email_verified_at FROM users WHERE email = :e",
        {"e": email},
    )
    if not user:
        raise HTTPException(
            status_code=400,
            detail=(
                "Compte FieldProof introuvable pour cet email. "
                "Inscrivez-vous d'abord sur FieldProof AI."
            ),
        )
    if user.get("email_verified_at"):
        return {
            "ok": True,
            "email": email,
            "message": "Email déjà vérifié. Vous pouvez vous connecter.",
        }
    _mark_email_verified(user["id"])
    return {
        "ok": True,
        "email": email,
        "message": "Email vérifié. Vous pouvez vous connecter.",
    }


@router.post("/resend-code", response_model=RegisterOut)
def resend_code(
    payload: ResendCodeIn,
    request: Request,
) -> RegisterOut:
    client = request.client.host if request.client else "unknown"
    if not check_login_rate_limit(f"resend:{client}:{payload.email}"):
        return rate_limit_response()  # type: ignore[return-value]

    user = db.fetch_one(
        "SELECT id, full_name, email_verified_at FROM users WHERE email = :e",
        {"e": payload.email},
    )
    # Always same response shape to limit enumeration
    msg = "Si un compte est en attente, un nouveau code a été envoyé."
    if not user or user.get("email_verified_at"):
        return RegisterOut(email=payload.email, message=msg)

    code = "000000" if uses_supabase_otp() else _issue_otp(user["id"])
    # Sync send so delivery failures surface (Render often blocks SMTP)
    try:
        send_verification_email(
            to_email=payload.email,
            code=code,
            full_name=user["full_name"] or payload.email,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"WARNING: OTP resend failed for {payload.email}: {exc}")
        detail = (
            "Envoi email indisponible pour le moment. "
            "Réessayez dans une minute."
        )
        err = str(exc).lower()
        if "rate_limit" in err or "rate limit" in err or "429" in err:
            detail = (
                "Limite d'envoi d'emails atteinte (quota gratuit). "
                "Réessayez dans environ une heure, puis vérifiez spam."
            )
        raise HTTPException(status_code=503, detail=detail) from exc
    return RegisterOut(email=payload.email, message=msg)


@router.post("/login", response_model=LoginOut)
def login(payload: LoginIn, request: Request) -> LoginOut:
    client = request.client.host if request.client else "unknown"
    if not check_login_rate_limit(f"{client}:{payload.email.lower().strip()}"):
        return rate_limit_response()  # type: ignore[return-value]
    ensure_demo_admin()
    user = db.fetch_one(
        """
        SELECT id, email, full_name, password_hash, is_active, email_verified_at
        FROM users WHERE email = :e
        """,
        {"e": payload.email.lower().strip()},
    )
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not user.get("email_verified_at"):
        raise HTTPException(
            status_code=403,
            detail="Email non vérifié. Entrez le code reçu par email.",
        )
    if not user.get("is_active"):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    memberships = db.fetch_all(
        """
        SELECT m.organization_id, m.roles_json, o.code AS org_code
        FROM memberships m
        LEFT JOIN organizations o ON o.id = m.organization_id
        WHERE m.user_id = :uid AND m.is_active = 1
        ORDER BY CASE WHEN o.code = 'PMSF-DEMO' THEN 0 ELSE 1 END, o.code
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
        # Prefer PMSF demo org when the user belongs to several (recruteur pack).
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
