"""SMTP mailer for email verification OTP.

Caller: app.routers.auth register / resend. Reads EMAIL_* / SMTP_* settings.
No prior mailer module. User: « CONTINU » register + verify email.
"""

from __future__ import annotations

import smtplib
from email.message import EmailMessage

from app.config import settings

# Captured in test/dev when SMTP is skipped — tests read via get_last_dev_otp().
_last_dev_otp: str | None = None


def get_last_dev_otp() -> str | None:
    return _last_dev_otp


def clear_last_dev_otp() -> None:
    global _last_dev_otp
    _last_dev_otp = None


def send_verification_email(*, to_email: str, code: str, full_name: str) -> None:
    """Send 6-digit verification code. In test (or missing SMTP), capture only."""
    global _last_dev_otp
    _last_dev_otp = code

    env = (settings.app_env or "").lower()
    if env == "test" or not settings.email_user or not settings.email_pass:
        print(f"[mailer] OTP for {to_email}: {code} (SMTP skipped)")
        return

    msg = EmailMessage()
    msg["Subject"] = "FieldProof AI — code de vérification"
    msg["From"] = f"{settings.email_from_name} <{settings.email_user}>"
    msg["To"] = to_email
    msg.set_content(
        f"Bonjour {full_name},\n\n"
        f"Votre code de vérification FieldProof AI est : {code}\n\n"
        f"Il expire dans {settings.email_otp_ttl_minutes} minutes.\n"
        f"Si vous n'avez pas demandé cette inscription, ignorez ce message.\n\n"
        f"— FieldProof AI\n"
    )

    # Keep SMTP short so free-tier cold starts + Gmail do not hang the HTTP request.
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=12) as smtp:
        smtp.ehlo()
        smtp.starttls()
        smtp.ehlo()
        smtp.login(settings.email_user, settings.email_pass)
        smtp.send_message(msg)
        print(f"[mailer] OTP sent to {to_email}")
