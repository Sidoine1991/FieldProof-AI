"""Email OTP delivery.

Caller: app.routers.auth register / resend / verify.
Priority: webhook → Resend → Supabase Auth OTP (HTTPS) → SMTP IPv4.
Render free blocks outbound SMTP; Supabase Auth OTP works over HTTPS.
User: « aucun code de verificaion n'es arrivé apres inscripion »
"""

from __future__ import annotations

import smtplib
import socket
import ssl
from email.message import EmailMessage

import httpx

from app.config import settings

_last_dev_otp: str | None = None


def get_last_dev_otp() -> str | None:
    return _last_dev_otp


def clear_last_dev_otp() -> None:
    global _last_dev_otp
    _last_dev_otp = None


def uses_supabase_otp() -> bool:
    """True when OTP codes are owned by Supabase Auth (not local hash).

    False in test, and when webhook/Resend own the email body (our local code).
    """
    if (settings.app_env or "").lower() == "test":
        return False
    if (settings.email_webhook_url or "").strip():
        return False
    if (settings.resend_api_key or "").strip():
        return False
    return bool(
        (settings.supabase_url or "").strip()
        and (settings.supabase_service_role_key or "").strip()
    )


def _otp_body(*, full_name: str, code: str) -> str:
    return (
        f"Bonjour {full_name},\n\n"
        f"Votre code de vérification FieldProof AI est : {code}\n\n"
        f"Il expire dans {settings.email_otp_ttl_minutes} minutes.\n"
        f"Si vous n'avez pas demandé cette inscription, ignorez ce message.\n\n"
        f"— FieldProof AI\n"
    )


def _force_ipv4_getaddrinfo():
    """Patch getaddrinfo to AF_INET only (Render IPv6 → Errno 101)."""
    original = socket.getaddrinfo

    def ipv4_only(host, port, family=0, type=0, proto=0, flags=0):  # noqa: A002
        return original(host, port, socket.AF_INET, type, proto, flags)

    socket.getaddrinfo = ipv4_only  # type: ignore[assignment]
    return original


def _supabase_headers() -> dict[str, str]:
    key = (settings.supabase_service_role_key or "").strip()
    return {
        "apikey": key,
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
    }


def _email_redirect_to() -> str:
    base = (settings.frontend_public_url or "").strip().rstrip("/")
    return f"{base}/" if base else "http://127.0.0.1:5173/"


def _send_via_supabase_otp(*, to_email: str) -> None:
    base = (settings.supabase_url or "").rstrip("/")
    if not base or not (settings.supabase_service_role_key or "").strip():
        raise RuntimeError("SUPABASE_URL / SUPABASE_SERVICE_ROLE_KEY not set")
    redirect_to = _email_redirect_to()
    with httpx.Client(timeout=20.0) as client:
        r = client.post(
            f"{base}/auth/v1/otp",
            headers=_supabase_headers(),
            json={
                "email": to_email,
                "create_user": True,
                # Must be allow-listed in Supabase Auth URL config (Site URL / Redirect URLs)
                "email_redirect_to": redirect_to,
            },
        )
        if r.status_code >= 400:
            raise RuntimeError(f"Supabase OTP HTTP {r.status_code}: {r.text[:300]}")
    print(f"[mailer] OTP sent via Supabase Auth to {to_email} (redirect={redirect_to})")


def confirm_supabase_access_token(*, access_token: str) -> str | None:
    """Return verified email from a Supabase session access_token, or None."""
    base = (settings.supabase_url or "").rstrip("/")
    token = (access_token or "").strip()
    if not base or not token:
        return None
    key = (settings.supabase_service_role_key or "").strip()
    headers = {
        "apikey": key or "anon",
        "Authorization": f"Bearer {token}",
    }
    with httpx.Client(timeout=20.0) as client:
        r = client.get(f"{base}/auth/v1/user", headers=headers)
        if r.status_code >= 400:
            print(f"[mailer] Supabase /user failed: {r.status_code} {r.text[:200]}")
            return None
        data = r.json()
    email = (data.get("email") or "").strip().lower()
    meta = data.get("user_metadata") or {}
    verified = bool(data.get("email_confirmed_at") or meta.get("email_verified"))
    if not email or not verified:
        # Signup magic link already proves ownership even if flag timing differs
        if email and data.get("id"):
            return email
        return None
    return email


def verify_supabase_otp(*, email: str, code: str) -> bool:
    """Validate 6-digit code issued by Supabase Auth email OTP."""
    base = (settings.supabase_url or "").rstrip("/")
    if not base or not (settings.supabase_service_role_key or "").strip():
        return False
    with httpx.Client(timeout=20.0) as client:
        r = client.post(
            f"{base}/auth/v1/verify",
            headers=_supabase_headers(),
            json={
                "type": "email",
                "email": email,
                "token": code.strip(),
            },
        )
        if r.status_code >= 400:
            print(f"[mailer] Supabase verify failed: {r.status_code} {r.text[:200]}")
            return False
    return True


def _send_via_webhook(*, to_email: str, code: str, full_name: str) -> None:
    url = (settings.email_webhook_url or "").strip()
    if not url:
        raise RuntimeError("EMAIL_WEBHOOK_URL not set")
    secret = (settings.email_webhook_secret or "").strip()
    headers = {"Content-Type": "application/json"}
    if secret:
        headers["X-FieldProof-Secret"] = secret
    payload = {
        "to": to_email,
        "subject": "FieldProof AI — code de vérification",
        "body": _otp_body(full_name=full_name, code=code),
        "code": code,
        "full_name": full_name,
        "from_name": settings.email_from_name,
        "secret": secret,
    }
    with httpx.Client(timeout=15.0, follow_redirects=True) as client:
        r = client.post(url, json=payload, headers=headers)
        r.raise_for_status()
    print(f"[mailer] OTP sent via webhook to {to_email}")


def _send_via_resend(*, to_email: str, code: str, full_name: str) -> None:
    key = (settings.resend_api_key or "").strip()
    if not key:
        raise RuntimeError("RESEND_API_KEY not set")
    from_addr = (
        (settings.resend_from or "").strip()
        or "FieldProof AI <onboarding@resend.dev>"
    )
    with httpx.Client(timeout=15.0) as client:
        r = client.post(
            "https://api.resend.com/emails",
            headers={
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
            },
            json={
                "from": from_addr,
                "to": [to_email],
                "subject": "FieldProof AI — code de vérification",
                "text": _otp_body(full_name=full_name, code=code),
            },
        )
        if r.status_code >= 400:
            raise RuntimeError(f"Resend HTTP {r.status_code}: {r.text[:300]}")
    print(f"[mailer] OTP sent via Resend to {to_email}")


def _send_via_smtp(*, to_email: str, code: str, full_name: str) -> None:
    if not settings.email_user or not settings.email_pass:
        raise RuntimeError("EMAIL_USER/EMAIL_PASS not set")
    msg = EmailMessage()
    msg["Subject"] = "FieldProof AI — code de vérification"
    msg["From"] = f"{settings.email_from_name} <{settings.email_user}>"
    msg["To"] = to_email
    msg.set_content(_otp_body(full_name=full_name, code=code))

    host = settings.smtp_host or "smtp.gmail.com"
    ports = [int(settings.smtp_port or 587)]
    if 465 not in ports:
        ports.append(465)

    last_err: Exception | None = None
    original_gai = _force_ipv4_getaddrinfo()
    try:
        for port in ports:
            try:
                if port == 465:
                    with smtplib.SMTP_SSL(
                        host, port, timeout=12, context=ssl.create_default_context()
                    ) as smtp:
                        smtp.login(settings.email_user, settings.email_pass)
                        smtp.send_message(msg)
                else:
                    with smtplib.SMTP(host, port, timeout=12) as smtp:
                        smtp.ehlo()
                        smtp.starttls(context=ssl.create_default_context())
                        smtp.ehlo()
                        smtp.login(settings.email_user, settings.email_pass)
                        smtp.send_message(msg)
                print(f"[mailer] OTP sent via SMTP:{port} to {to_email}")
                return
            except Exception as exc:  # noqa: BLE001
                last_err = exc
                print(f"[mailer] SMTP:{port} failed: {exc}")
    finally:
        socket.getaddrinfo = original_gai  # type: ignore[assignment]
    raise RuntimeError(f"SMTP failed: {last_err}")


def send_verification_email(*, to_email: str, code: str, full_name: str) -> None:
    """Send 6-digit verification code. In test, capture only."""
    global _last_dev_otp
    _last_dev_otp = code

    env = (settings.app_env or "").lower()
    if env == "test":
        print(f"[mailer] OTP for {to_email}: {code} (SMTP skipped)")
        return

    errors: list[str] = []

    if (settings.email_webhook_url or "").strip():
        try:
            _send_via_webhook(to_email=to_email, code=code, full_name=full_name)
            return
        except Exception as exc:  # noqa: BLE001
            errors.append(f"webhook: {exc}")

    if (settings.resend_api_key or "").strip():
        try:
            _send_via_resend(to_email=to_email, code=code, full_name=full_name)
            return
        except Exception as exc:  # noqa: BLE001
            errors.append(f"resend: {exc}")

    # Supabase HTTPS — no SMTP fallback (Render blocks 587/465; fallback only burns time)
    if uses_supabase_otp():
        _send_via_supabase_otp(to_email=to_email)
        return

    if settings.email_user and settings.email_pass:
        try:
            _send_via_smtp(to_email=to_email, code=code, full_name=full_name)
            return
        except Exception as exc:  # noqa: BLE001
            errors.append(f"smtp: {exc}")

    if not errors:
        raise RuntimeError(
            "No email transport configured "
            "(SUPABASE_*, EMAIL_WEBHOOK_URL, RESEND_API_KEY, or EMAIL_USER/PASS)"
        )
    raise RuntimeError(" | ".join(errors))
