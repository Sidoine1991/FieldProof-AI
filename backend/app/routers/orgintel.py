"""Organization Intelligence + donor deliverables + community feedback.

Caller: main.py include_router(orgintel.router, prefix=/api/v1).
No prior orgintel router. Tables: donor_deliverables, community_feedback;
service: org_intelligence.build_org_intelligence.
User: « oui vas » après décisions stratégiques 1.0.
"""

from __future__ import annotations

from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query

from app import db
from app.deps import AuthUser, require_admin
from app.schemas import (
    CommunityFeedbackIn,
    CommunityFeedbackStatusIn,
    DeliverableRequirementIn,
    DonorDeliverableIn,
    DonorDeliverableStatusIn,
)
from app.services import deliverable_checklist, org_intelligence

router = APIRouter(tags=["org-intelligence"])


def _assert_project_in_org(project_id: str | None, org: str) -> None:
    if not project_id:
        return
    row = db.fetch_one(
        "SELECT id FROM projects WHERE id = :id AND organization_id = :org",
        {"id": project_id, "org": org},
    )
    if not row:
        raise HTTPException(status_code=400, detail="project_id hors organisation")


def _assert_convention_in_org(convention_id: str | None, org: str) -> None:
    if not convention_id:
        return
    row = db.fetch_one(
        "SELECT id FROM conventions WHERE id = :id AND organization_id = :org",
        {"id": convention_id, "org": org},
    )
    if not row:
        raise HTTPException(
            status_code=400, detail="convention_id hors organisation"
        )


@router.get("/organization-intelligence")
def get_organization_intelligence(
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    payload = org_intelligence.build_org_intelligence(user.organization_id)
    if payload is None:
        raise HTTPException(status_code=404, detail="Organization not found")
    return payload


@router.get("/donor-deliverables")
def list_donor_deliverables(
    user: Annotated[AuthUser, Depends(require_admin)],
    status: str | None = Query(None),
) -> dict:
    items = deliverable_checklist.summarize_org_deliverables(user.organization_id)
    if status:
        items = [i for i in items if str(i.get("status")) == status]
    return {"items": items, "count": len(items)}


@router.get("/donor-deliverables/{deliverable_id}/checklist")
def get_deliverable_checklist(
    deliverable_id: str,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    payload = deliverable_checklist.build_checklist(
        user.organization_id, deliverable_id
    )
    if payload is None:
        raise HTTPException(status_code=404, detail="Deliverable not found")
    return payload


@router.post("/donor-deliverables/{deliverable_id}/requirements")
def add_deliverable_requirement(
    deliverable_id: str,
    payload: DeliverableRequirementIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    row = db.fetch_one(
        "SELECT id FROM donor_deliverables WHERE id = :id AND organization_id = :org",
        {"id": deliverable_id, "org": user.organization_id},
    )
    if not row:
        raise HTTPException(status_code=404, detail="Deliverable not found")
    if payload.requirement_key not in deliverable_checklist.REQUIREMENT_KEYS:
        raise HTTPException(status_code=400, detail="requirement_key inconnu")
    rid = str(uuid4())
    label = payload.label or deliverable_checklist.REQUIREMENT_KEYS[
        payload.requirement_key
    ]
    db.execute(
        """
        INSERT INTO deliverable_requirements (
            id, organization_id, deliverable_id, requirement_key,
            label, min_count, sort_order
        ) VALUES (:id, :org, :did, :key, :label, :minc, :sort)
        """,
        {
            "id": rid,
            "org": user.organization_id,
            "did": deliverable_id,
            "key": payload.requirement_key,
            "label": label,
            "minc": payload.min_count,
            "sort": payload.sort_order,
        },
    )
    return {"id": rid, "requirement_key": payload.requirement_key}


@router.post("/donor-deliverables")
def create_donor_deliverable(
    payload: DonorDeliverableIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    if str(payload.organization_id) != user.organization_id:
        raise HTTPException(status_code=403, detail="Organization mismatch")
    conv = str(payload.convention_id) if payload.convention_id else None
    proj = str(payload.project_id) if payload.project_id else None
    _assert_convention_in_org(conv, user.organization_id)
    _assert_project_in_org(proj, user.organization_id)
    did = str(uuid4())
    db.execute(
        """
        INSERT INTO donor_deliverables (
            id, organization_id, convention_id, project_id, donor_label,
            title, report_type, due_date, status, notes
        ) VALUES (
            :id, :org, :conv, :proj, :donor, :title, :rtype, :due, :st, :notes
        )
        """,
        {
            "id": did,
            "org": user.organization_id,
            "conv": conv,
            "proj": proj,
            "donor": payload.donor_label,
            "title": payload.title,
            "rtype": payload.report_type,
            "due": payload.due_date.isoformat() if payload.due_date else None,
            "st": payload.status,
            "notes": payload.notes,
        },
    )
    return {"id": did, "status": payload.status}


@router.patch("/donor-deliverables/{deliverable_id}")
def update_donor_deliverable(
    deliverable_id: str,
    payload: DonorDeliverableStatusIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    row = db.fetch_one(
        "SELECT id FROM donor_deliverables WHERE id = :id AND organization_id = :org",
        {"id": deliverable_id, "org": user.organization_id},
    )
    if not row:
        raise HTTPException(status_code=404, detail="Deliverable not found")
    db.execute(
        """
        UPDATE donor_deliverables SET status = :st
        WHERE id = :id AND organization_id = :org
        """,
        {"st": payload.status, "id": deliverable_id, "org": user.organization_id},
    )
    return {"id": deliverable_id, "status": payload.status}


@router.get("/community-feedback")
def list_community_feedback(
    user: Annotated[AuthUser, Depends(require_admin)],
    status: str | None = Query(None),
) -> dict:
    sql = """
        SELECT id, organization_id, project_id, locality, channel, category,
               sentiment, message, status, reported_at, created_at
        FROM community_feedback WHERE organization_id = :org
    """
    params: dict = {"org": user.organization_id}
    if status:
        sql += " AND status = :st"
        params["st"] = status
    sql += " ORDER BY created_at DESC"
    items = db.fetch_all(sql, params)
    return {"items": items, "count": len(items)}


@router.post("/community-feedback")
def create_community_feedback(
    payload: CommunityFeedbackIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    if str(payload.organization_id) != user.organization_id:
        raise HTTPException(status_code=403, detail="Organization mismatch")
    proj = str(payload.project_id) if payload.project_id else None
    _assert_project_in_org(proj, user.organization_id)
    fid = str(uuid4())
    db.execute(
        """
        INSERT INTO community_feedback (
            id, organization_id, project_id, locality, channel, category,
            sentiment, message, status, reported_at
        ) VALUES (
            :id, :org, :proj, :loc, :ch, :cat, :sent, :msg, :st, :reported
        )
        """,
        {
            "id": fid,
            "org": user.organization_id,
            "proj": proj,
            "loc": payload.locality,
            "ch": payload.channel,
            "cat": payload.category,
            "sent": payload.sentiment,
            "msg": payload.message,
            "st": payload.status,
            "reported": (
                payload.reported_at.isoformat() if payload.reported_at else None
            ),
        },
    )
    return {"id": fid, "status": payload.status}


@router.patch("/community-feedback/{feedback_id}")
def update_community_feedback(
    feedback_id: str,
    payload: CommunityFeedbackStatusIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    row = db.fetch_one(
        "SELECT id FROM community_feedback WHERE id = :id AND organization_id = :org",
        {"id": feedback_id, "org": user.organization_id},
    )
    if not row:
        raise HTTPException(status_code=404, detail="Feedback not found")
    db.execute(
        """
        UPDATE community_feedback SET status = :st
        WHERE id = :id AND organization_id = :org
        """,
        {"st": payload.status, "id": feedback_id, "org": user.organization_id},
    )
    return {"id": feedback_id, "status": payload.status}
