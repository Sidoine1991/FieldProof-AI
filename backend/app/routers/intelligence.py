"""Phase 4: report workflow, alerts, 5 AI assistants + audit runs.

Caller: main.py include_router(intelligence.router, prefix=/api/v1).
No prior intelligence router. Tables: report_approvals, alerts, ai_runs.
User: « CONINU » Phase 4.
"""

from __future__ import annotations

import json
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query

from app import db
from app.deps import AuthUser, require_admin
from app.schemas import (
    AiAssistIn,
    AlertAckIn,
    LlmProviderValidateIn,
    ReportTransitionIn,
)
from app.services import alerts_engine, assistants, llm_client, user_llm_keys

router = APIRouter(tags=["intelligence"])

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "draft": {"in_review", "rejected"},
    "in_review": {"approved", "rejected", "draft"},
    "approved": {"published", "in_review"},
    "rejected": {"draft"},
    "published": set(),
}


@router.post("/reports/{report_id}/transition")
def transition_report(
    report_id: str,
    payload: ReportTransitionIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    report = db.fetch_one(
        "SELECT * FROM reports WHERE id = :id AND organization_id = :org",
        {"id": report_id, "org": user.organization_id},
    )
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    current = str(report.get("status") or "draft")
    allowed = ALLOWED_TRANSITIONS.get(current, set())
    if payload.to_status not in allowed:
        raise HTTPException(
            status_code=400,
            detail=f"Transition {current} → {payload.to_status} interdite",
        )
    db.execute(
        "UPDATE reports SET status = :st WHERE id = :id",
        {"st": payload.to_status, "id": report_id},
    )
    aid = str(uuid4())
    db.execute(
        """
        INSERT INTO report_approvals (
            id, organization_id, report_id, from_status, to_status, user_id, notes
        ) VALUES (:id, :org, :rid, :frm, :to, :uid, :notes)
        """,
        {
            "id": aid,
            "org": user.organization_id,
            "rid": report_id,
            "frm": current,
            "to": payload.to_status,
            "uid": user.user_id,
            "notes": payload.notes,
        },
    )
    db.execute(
        """
        INSERT INTO audit_events (
            id, organization_id, user_id, action, entity_type, entity_id, detail_json
        ) VALUES (
            :id, :org, :uid, 'report_transition', 'report', :eid, :detail
        )
        """,
        {
            "id": str(uuid4()),
            "org": user.organization_id,
            "uid": user.user_id,
            "eid": report_id,
            "detail": json.dumps(
                {"from": current, "to": payload.to_status}, ensure_ascii=False
            ),
        },
    )
    return {
        "report_id": report_id,
        "from_status": current,
        "to_status": payload.to_status,
        "approval_id": aid,
    }


@router.get("/reports/{report_id}/approvals")
def list_approvals(
    report_id: str,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    items = db.fetch_all(
        """
        SELECT id, report_id, from_status, to_status, user_id, notes, created_at
        FROM report_approvals
        WHERE organization_id = :org AND report_id = :rid
        ORDER BY created_at DESC
        """,
        {"org": user.organization_id, "rid": report_id},
    )
    return {"items": items, "count": len(items)}


@router.get("/alerts")
def list_alerts(
    user: Annotated[AuthUser, Depends(require_admin)],
    status: str | None = Query(None),
) -> dict:
    sql = """
        SELECT id, organization_id, severity, category, title, message,
               source_kind, entity_type, entity_id, status, fingerprint, created_at
        FROM alerts WHERE organization_id = :org
    """
    params: dict = {"org": user.organization_id}
    if status:
        sql += " AND status = :st"
        params["st"] = status
    sql += " ORDER BY created_at DESC"
    items = db.fetch_all(sql, params)
    return {"items": items, "count": len(items)}


@router.post("/alerts/scan")
def scan_alerts(user: Annotated[AuthUser, Depends(require_admin)]) -> dict:
    return alerts_engine.scan_organization(user.organization_id)


@router.post("/alerts/{alert_id}/ack")
def ack_alert(
    alert_id: str,
    payload: AlertAckIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    row = db.fetch_one(
        "SELECT * FROM alerts WHERE id = :id AND organization_id = :org",
        {"id": alert_id, "org": user.organization_id},
    )
    if not row:
        raise HTTPException(status_code=404, detail="Alert not found")
    if payload.status == "closed":
        db.execute(
            """
            UPDATE alerts SET status = :st, resolved_at = CURRENT_TIMESTAMP
            WHERE id = :id
            """,
            {"st": payload.status, "id": alert_id},
        )
    else:
        db.execute(
            "UPDATE alerts SET status = :st, resolved_at = NULL WHERE id = :id",
            {"st": payload.status, "id": alert_id},
        )
    return {"id": alert_id, "status": payload.status}


@router.get("/ai/assistants")
def list_assistants(
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    items = [{"key": k, "label": v} for k, v in assistants.ASSISTANTS.items()]
    return {"items": items, "count": len(items)}


@router.post("/ai/assistants/{assistant_key}/run")
def run_assistant(
    assistant_key: str,
    payload: AiAssistIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    if str(payload.organization_id) != user.organization_id:
        raise HTTPException(status_code=403, detail="Organization mismatch")
    if assistant_key not in assistants.ASSISTANTS:
        raise HTTPException(status_code=404, detail="Unknown assistant")
    try:
        response = assistants.run_assistant(
            assistant_key,
            organization_id=user.organization_id,
            period_label=payload.period_label,
            query=payload.query,
            project_id=str(payload.project_id) if payload.project_id else None,
            convention_id=str(payload.convention_id)
            if payload.convention_id
            else None,
            user_id=user.user_id,
        )
    except Exception as exc:  # noqa: BLE001 — surface actionable error to UI
        raise HTTPException(
            status_code=500,
            detail=f"Assistant échoué: {exc}",
        ) from exc
    rid = str(uuid4())
    db.execute(
        """
        INSERT INTO ai_runs (
            id, organization_id, user_id, assistant_key, period_label,
            query_text, response_json, confidence
        ) VALUES (
            :id, :org, :uid, :key, :period, :q, :resp, :conf
        )
        """,
        {
            "id": rid,
            "org": user.organization_id,
            "uid": user.user_id,
            "key": assistant_key,
            "period": payload.period_label,
            "q": payload.query,
            "resp": json.dumps(response, ensure_ascii=False),
            "conf": response.get("confidence"),
        },
    )
    return {"run_id": rid, **response}


@router.get("/ai/runs")
def list_ai_runs(
    user: Annotated[AuthUser, Depends(require_admin)],
    limit: int = Query(20, ge=1, le=100),
) -> dict:
    items = db.fetch_all(
        """
        SELECT id, assistant_key, period_label, query_text, confidence, created_at
        FROM ai_runs WHERE organization_id = :org
        ORDER BY created_at DESC LIMIT :lim
        """,
        {"org": user.organization_id, "lim": limit},
    )
    return {"items": items, "count": len(items)}


@router.get("/ai/providers")
def list_ai_providers(
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    items = user_llm_keys.list_provider_status(user.user_id)
    byok_rows = [i for i in items if i.get("byok") and i.get("configured")]
    active = user_llm_keys.load_active_key(user.user_id)
    server = user_llm_keys.load_server_fallback_key()
    source = "none"
    if byok_rows and active and any(i["provider"] == active[0] for i in byok_rows):
        source = "byok"
    elif server and active and active[0] == server[0]:
        source = "server_fallback"
    elif active:
        source = "byok"
    return {
        "items": items,
        "count": len(items),
        "active_provider": active[0] if active else None,
        "key_source": source,
        "server_fallback_provider": server[0] if server else None,
        "note": (
            "BYOK utilisateur prioritaire. Sans clé perso : fallback démo "
            "Groq → Gemini → FreeLLM (variables Render). "
            "Jamais renvoyée en clair ; FieldProof ne revend pas l’accès."
        ),
    }


@router.post("/ai/providers/validate")
def validate_ai_provider(
    payload: LlmProviderValidateIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    try:
        provider = llm_client.normalize_provider(payload.provider)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    try:
        result = llm_client.validate_key(provider, payload.api_key)
    except ValueError as exc:
        detail = str(exc)
        # Billing / credits: keep 402 semantics visible for the UI.
        code = 402 if "402" in detail or "crédits" in detail.lower() else 400
        raise HTTPException(status_code=code, detail=detail) from exc
    saved = user_llm_keys.upsert_validated_key(
        user.user_id, provider, payload.api_key
    )
    return {
        "ok": True,
        "provider": saved["provider"],
        "last4": saved["last4"],
        "status": "valid",
        "validated": True,
        "sample": result.get("sample"),
    }


@router.delete("/ai/providers/{provider}")
def delete_ai_provider(
    provider: str,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    try:
        prov = llm_client.normalize_provider(provider)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    ok = user_llm_keys.revoke_key(user.user_id, prov)
    if not ok:
        raise HTTPException(status_code=404, detail="Clé introuvable")
    return {"ok": True, "provider": prov, "status": "revoked"}
