"""Centralized immutable audit-event logger.

Writes security- and business-critical mutations to `audit_events` so every
organization can trace who changed what and when (donor / auditor compliance).
"""

from __future__ import annotations

import json
from typing import Any
from uuid import uuid4

from app import db


def record_audit(
    *,
    organization_id: str | None,
    user_id: str | None,
    action: str,
    entity_type: str | None = None,
    entity_id: str | None = None,
    detail: dict[str, Any] | None = None,
) -> str:
    """Persist an audit trail event. Returns generated event id."""
    event_id = str(uuid4())
    db.execute(
        """
        INSERT INTO audit_events (
            id, organization_id, user_id, action, entity_type, entity_id, detail_json
        ) VALUES (
            :id, :org, :uid, :action, :etype, :eid, :detail
        )
        """,
        {
            "id": event_id,
            "org": organization_id,
            "uid": user_id,
            "action": action,
            "etype": entity_type,
            "eid": entity_id,
            "detail": json.dumps(detail or {}, ensure_ascii=False, default=str),
        },
    )
    return event_id
