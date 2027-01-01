"""Persist / load encrypted BYOK LLM keys per user.

Caller files/lines (planned):
- backend/app/routers/intelligence.py — GET/POST/DELETE /api/v1/ai/providers*
- backend/app/routers/admin.py — generate_report / ai_enrich_report load_active_key()
No prior file serves this purpose (no user_llm_keys helper under services/).
Reads/writes table user_llm_keys: user_id, provider, ciphertext, last4,
validated_at, is_active. User verbatim instruction: « Implement the plan as
specified, it is attached for your reference. Do NOT edit the plan file itself. »
"""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from app import db
from app.services import secret_box
from app.services.llm_client import PROVIDERS, normalize_provider

_PROVIDER_PREF = ("groq", "anthropic", "gemini", "freellm")


def list_provider_status(user_id: str) -> list[dict[str, Any]]:
    rows = db.fetch_all(
        """
        SELECT provider, last4, validated_at, is_active
        FROM user_llm_keys WHERE user_id = :uid
        """,
        {"uid": user_id},
    )
    by_p = {str(r["provider"]): r for r in rows}
    server = load_server_fallback_key()
    items: list[dict[str, Any]] = []
    for key, meta in PROVIDERS.items():
        # BYOK UI: anthropic stays user-only; freellm is server/local fallback.
        if key == "freellm":
            # Shown as platform fallback, not a BYOK slot users paste into.
            items.append(
                {
                    "provider": key,
                    "label": meta["label"],
                    "hint": meta["hint"],
                    "configured": bool(server and server[0] == "freellm"),
                    "last4": None,
                    "validated_at": None,
                    "status": (
                        "server_fallback"
                        if server and server[0] == "freellm"
                        else "missing"
                    ),
                    "byok": False,
                }
            )
            continue
        row = by_p.get(key)
        active = bool(row and int(row.get("is_active") or 0) == 1)
        items.append(
            {
                "provider": key,
                "label": meta["label"],
                "hint": meta["hint"],
                "configured": active,
                "last4": row.get("last4") if active else None,
                "validated_at": row.get("validated_at") if active else None,
                "status": "valid" if active else "missing",
                "byok": True,
            }
        )
    return items


def upsert_validated_key(user_id: str, provider: str, api_key: str) -> dict[str, Any]:
    prov = normalize_provider(provider)
    cipher = secret_box.encrypt_secret(api_key.strip())
    suffix = secret_box.last4(api_key.strip())
    existing = db.fetch_one(
        """
        SELECT id FROM user_llm_keys
        WHERE user_id = :uid AND provider = :prov
        """,
        {"uid": user_id, "prov": prov},
    )
    if existing:
        db.execute(
            """
            UPDATE user_llm_keys
            SET ciphertext = :ct, last4 = :l4, validated_at = CURRENT_TIMESTAMP,
                is_active = 1
            WHERE id = :id
            """,
            {"ct": cipher, "l4": suffix, "id": existing["id"]},
        )
        kid = existing["id"]
    else:
        kid = str(uuid4())
        db.execute(
            """
            INSERT INTO user_llm_keys (
                id, user_id, provider, ciphertext, last4, validated_at, is_active
            ) VALUES (
                :id, :uid, :prov, :ct, :l4, CURRENT_TIMESTAMP, 1
            )
            """,
            {
                "id": kid,
                "uid": user_id,
                "prov": prov,
                "ct": cipher,
                "l4": suffix,
            },
        )
    return {
        "id": kid,
        "provider": prov,
        "last4": suffix,
        "status": "valid",
    }


def revoke_key(user_id: str, provider: str) -> bool:
    prov = normalize_provider(provider)
    row = db.fetch_one(
        """
        SELECT id FROM user_llm_keys
        WHERE user_id = :uid AND provider = :prov
        """,
        {"uid": user_id, "prov": prov},
    )
    if not row:
        return False
    db.execute("DELETE FROM user_llm_keys WHERE id = :id", {"id": row["id"]})
    return True


def load_active_key(user_id: str) -> tuple[str, str] | None:
    """Return first (provider, api_key): user BYOK first, else server demo."""
    cands = list_llm_candidates(user_id)
    return cands[0] if cands else None


def list_llm_candidates(user_id: str) -> list[tuple[str, str]]:
    """Ordered candidates for cascade: BYOK keys, then server Gemini→Groq→FreeLLM."""
    out: list[tuple[str, str]] = []
    seen: set[str] = set()
    rows = db.fetch_all(
        """
        SELECT provider, ciphertext, validated_at
        FROM user_llm_keys
        WHERE user_id = :uid AND is_active = 1
        ORDER BY validated_at DESC
        """,
        {"uid": user_id},
    )
    if rows:
        by_prov = {str(r["provider"]): r for r in rows}
        ordered: list[dict] = []
        for pref in _PROVIDER_PREF:
            if pref in by_prov:
                ordered.append(by_prov.pop(pref))
        ordered.extend(by_prov.values())
        for chosen in ordered:
            try:
                plain = secret_box.decrypt_secret(str(chosen["ciphertext"]))
            except ValueError:
                continue
            prov = str(chosen["provider"])
            if prov not in seen:
                out.append((prov, plain))
                seen.add(prov)
    for prov, key in list_server_fallback_candidates():
        if prov not in seen:
            out.append((prov, key))
            seen.add(prov)
    return out


def list_server_fallback_candidates() -> list[tuple[str, str]]:
    """Demo order: Gemini → Groq → FreeLLM (env on Render / local)."""
    from app.config import settings

    out: list[tuple[str, str]] = []
    gemini = (settings.gemini_api_key or "").strip()
    if gemini:
        out.append(("gemini", gemini))
    groq = (settings.groq_api_key or "").strip()
    if groq:
        out.append(("groq", groq))
    freellm = (settings.freellm_api_key or "").strip()
    base = (settings.freellm_base_url or "").strip()
    # Skip unreachable localhost FreeLLM on hosted runtimes (e.g. Render).
    if freellm and base and not _is_loopback_url(base):
        out.append(("freellm", freellm))
    elif freellm and base and _is_loopback_url(base):
        # Local/dev only.
        out.append(("freellm", freellm))
    return out


def load_server_fallback_key() -> tuple[str, str] | None:
    cands = list_server_fallback_candidates()
    return cands[0] if cands else None


def _is_loopback_url(url: str) -> bool:
    u = (url or "").lower()
    return "127.0.0.1" in u or "localhost" in u
