"""Encrypt/decrypt user secrets at rest (Fernet derived from JWT_SECRET).

Caller: llm key routes (intelligence.py) + report_ai BYOK load via llm key helpers.
No prior secret_box / Fernet module in backend/app/services/.
Reads/writes opaque ciphertext strings for user_llm_keys.ciphertext; derives key
from settings.jwt_secret. User: « Clés API utilisateur (Groq / Claude / Gemini)
pour rapports IA — Implement the plan as specified ».
"""

from __future__ import annotations

import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from app.config import settings


def _fernet() -> Fernet:
    # 32 url-safe base64 bytes required by Fernet; derive stably from JWT secret.
    digest = hashlib.sha256(settings.jwt_secret.encode("utf-8")).digest()
    key = base64.urlsafe_b64encode(digest)
    return Fernet(key)


def encrypt_secret(plain: str) -> str:
    token = _fernet().encrypt(plain.encode("utf-8"))
    return token.decode("ascii")


def decrypt_secret(ciphertext: str) -> str:
    try:
        raw = _fernet().decrypt(ciphertext.encode("ascii"))
    except InvalidToken as exc:
        raise ValueError("Unable to decrypt secret") from exc
    return raw.decode("utf-8")


def last4(secret: str) -> str:
    cleaned = (secret or "").strip()
    if len(cleaned) <= 4:
        return cleaned
    return cleaned[-4:]
