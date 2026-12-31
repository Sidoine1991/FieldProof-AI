"""Behaviour under test: save_base64 + exists + path safety.
Module: app.services.storage. Existing tests: none.
User: « ontinu » Phase 1 restante.
"""

from __future__ import annotations

import base64
import hashlib

from app.config import settings
from app.services import storage


def test_save_base64_roundtrip(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(settings, "storage_root", str(tmp_path))

    raw = b"fieldproof-evidence-bytes"
    b64 = base64.b64encode(raw).decode("ascii")
    digest = hashlib.sha256(raw).hexdigest()
    saved = storage.save_base64(
        organization_id="org-1",
        evidence_id="ev-1",
        content_base64=b64,
        expected_sha256=digest,
    )
    assert saved["content_sha256"] == digest
    assert storage.exists(saved["storage_key"])
    assert storage.resolve_path(saved["storage_key"]).read_bytes() == raw
