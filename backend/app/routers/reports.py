"""Reports drafts (activity, quarterly, annual, convention).

Caller: main.py include_router(reports.router, prefix=/api/v1).
No prior file. Table: reports. Schema: ReportIn.
User: "vas propre, mais u ne dois pas mere les données mais u consrui l'archiecure comple, nos donness serons uilisé lors des demos".
"""

from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException

from app import db
from app.deps import AuthUser, get_current_user, require_admin
from app.schemas import ReportIn
from app.services.audit import record_audit

router = APIRouter(tags=["reports"])


@router.get("/reports")
def list_reports(
    user: Annotated[AuthUser, Depends(get_current_user)],
) -> dict:
    items = db.fetch_all(
        "SELECT id, organization_id, project_id, convention_id, report_type, "
        "period_label, title, status, payload_json, created_at FROM reports "
        "WHERE organization_id = :org ORDER BY created_at DESC",
        {"org": user.organization_id},
    )
    return {"items": items, "count": len(items)}


@router.post("/reports", status_code=201)
def create_report(
    payload: ReportIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    rid = str(uuid4())
    org_id = user.organization_id
    db.execute(
        """
        INSERT INTO reports (
            id, organization_id, project_id, convention_id, report_type,
            period_label, title, status, payload_json
        ) VALUES (
            :id, :org, :proj, :conv, :rtype, :period, :title, :status, :payload
        )
        """,
        {
            "id": rid,
            "org": org_id,
            "proj": str(payload.project_id) if payload.project_id else None,
            "conv": str(payload.convention_id) if payload.convention_id else None,
            "rtype": payload.report_type,
            "period": payload.period_label,
            "title": payload.title,
            "status": payload.status,
            "payload": payload.payload_json,
        },
    )
    record_audit(
        organization_id=org_id,
        user_id=user.user_id,
        action="report.create",
        entity_type="report",
        entity_id=rid,
        detail={"title": payload.title, "period_label": payload.period_label},
    )
    data = payload.model_dump(mode="json")
    data["organization_id"] = org_id
    return {"id": rid, **data}


@router.delete("/reports/{report_id}")
def delete_report(
    report_id: str,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    row = db.fetch_one(
        "SELECT id, status FROM reports WHERE id = :id AND organization_id = :org",
        {"id": report_id, "org": user.organization_id},
    )
    if not row:
        raise HTTPException(status_code=404, detail="Report not found")
    db.execute(
        "DELETE FROM report_approvals WHERE report_id = :id",
        {"id": report_id},
    )
    db.execute(
        "DELETE FROM reports WHERE id = :id AND organization_id = :org",
        {"id": report_id, "org": user.organization_id},
    )
    record_audit(
        organization_id=user.organization_id,
        user_id=user.user_id,
        action="report.delete",
        entity_type="report",
        entity_id=report_id,
        detail={"previous_status": row.get("status")},
    )
    return {
        "ok": True,
        "id": report_id,
        "previous_status": row.get("status"),
        "status": "deleted",
    }
