"""Reports drafts (activity, quarterly, annual, convention).

Caller: main.py include_router(reports.router, prefix=/api/v1).
No prior file. Table: reports. Schema: ReportIn.
User: "vas propre, mais u ne dois pas mere les données mais u consrui l'archiecure comple, nos donness serons uilisé lors des demos".
"""

from uuid import uuid4

from fastapi import APIRouter, Query

from app import db
from app.schemas import ReportIn

router = APIRouter(tags=["reports"])


@router.get("/reports")
def list_reports(organization_id: str | None = Query(None)) -> dict:
    sql = (
        "SELECT id, organization_id, project_id, convention_id, report_type, "
        "period_label, title, status, payload_json, created_at FROM reports"
    )
    params: dict = {}
    if organization_id:
        sql += " WHERE organization_id = :org"
        params["org"] = organization_id
    sql += " ORDER BY created_at DESC"
    items = db.fetch_all(sql, params)
    return {"items": items, "count": len(items)}


@router.post("/reports", status_code=201)
def create_report(payload: ReportIn) -> dict:
    rid = str(uuid4())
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
            "org": str(payload.organization_id),
            "proj": str(payload.project_id) if payload.project_id else None,
            "conv": str(payload.convention_id) if payload.convention_id else None,
            "rtype": payload.report_type,
            "period": payload.period_label,
            "title": payload.title,
            "status": payload.status,
            "payload": payload.payload_json,
        },
    )
    return {"id": rid, **payload.model_dump(mode="json")}
