"""Local object storage for evidence blobs (S3 interface later).

Caller: routers/sync.py sync_evidence. No prior storage.py.
Writes under settings.storage_root; updates evidences.storage_key.
User: « ontinu » Phase 1 restante.
"""

from __future__ import annotations

import base64
import hashlib
from pathlib import Path

from app.config import settings


def _root() -> Path:
    path = Path(settings.storage_root)
    path.mkdir(parents=True, exist_ok=True)
    return path


def evidence_key(organization_id: str, evidence_id: str) -> str:
    return f"evidences/{organization_id}/{evidence_id}"


def save_base64(
    *,
    organization_id: str,
    evidence_id: str,
    content_base64: str,
    expected_sha256: str | None = None,
) -> dict:
    raw = base64.b64decode(content_base64)
    digest = hashlib.sha256(raw).hexdigest()
    if expected_sha256 and digest.lower() != expected_sha256.lower():
        raise ValueError("content_sha256 mismatch with uploaded bytes")

    key = evidence_key(organization_id, evidence_id)
    dest = _root() / key
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(raw)
    return {
        "storage_key": key,
        "size_bytes": len(raw),
        "content_sha256": digest,
        "backend": "local",
    }


def resolve_path(storage_key: str) -> Path:
    path = (_root() / storage_key).resolve()
    root = _root().resolve()
    if not str(path).startswith(str(root)):
        raise ValueError("invalid storage key")
    return path


def exists(storage_key: str) -> bool:
    try:
        return resolve_path(storage_key).is_file()
    except ValueError:
        return False
