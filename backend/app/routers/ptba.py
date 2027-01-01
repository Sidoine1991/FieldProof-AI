"""PTBA annual plans and hierarchical nodes (OS→R→Action→Activité).

Caller: main.py include_router(ptba.router, prefix=/api/v1).
No prior file. Tables: ptbas, ptba_nodes. Schemas: PtbaIn, PtbaNodeIn.
User: "vas propre… architecture comple… demos".
"""

from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query

from app import db
from app.deps import AuthUser, get_current_user, require_admin
from app.schemas import PtbaIn, PtbaNodeIn
from app.services.audit import record_audit

router = APIRouter(tags=["ptba"])


def _assert_ptba_in_org(ptba_id: str, org_id: str) -> None:
    row = db.fetch_one(
        "SELECT id FROM ptbas WHERE id = :id AND organization_id = :org",
        {"id": ptba_id, "org": org_id},
    )
    if not row:
        raise HTTPException(status_code=404, detail="PTBA not found")


@router.get("/ptbas")
def list_ptbas(
    user: Annotated[AuthUser, Depends(get_current_user)],
    project_id: str | None = Query(None),
) -> dict:
    sql = (
        "SELECT id, organization_id, project_id, convention_id, year, title, "
        "currency, total_budget, status FROM ptbas WHERE organization_id = :org"
    )
    params: dict = {"org": user.organization_id}
    if project_id:
        sql += " AND project_id = :proj"
        params["proj"] = project_id
    sql += " ORDER BY year DESC, title"
    items = db.fetch_all(sql, params)
    return {"items": items, "count": len(items)}


@router.post("/ptbas", status_code=201)
def create_ptba(
    payload: PtbaIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    pid = str(uuid4())
    org_id = user.organization_id
    db.execute(
        """
        INSERT INTO ptbas (
            id, organization_id, project_id, convention_id, year, title,
            currency, total_budget, status
        ) VALUES (
            :id, :org, :proj, :conv, :year, :title, :currency, :budget, :status
        )
        """,
        {
            "id": pid,
            "org": org_id,
            "proj": str(payload.project_id) if payload.project_id else None,
            "conv": str(payload.convention_id) if payload.convention_id else None,
            "year": payload.year,
            "title": payload.title,
            "currency": payload.currency,
            "budget": payload.total_budget,
            "status": payload.status,
        },
    )
    record_audit(
        organization_id=org_id,
        user_id=user.user_id,
        action="ptba.create",
        entity_type="ptba",
        entity_id=pid,
        detail={"year": payload.year, "title": payload.title},
    )
    data = payload.model_dump(mode="json")
    data["organization_id"] = org_id
    return {"id": pid, **data}


@router.get("/ptbas/{ptba_id}/nodes")
def list_ptba_nodes(
    ptba_id: str,
    user: Annotated[AuthUser, Depends(get_current_user)],
) -> dict:
    _assert_ptba_in_org(ptba_id, user.organization_id)
    items = db.fetch_all(
        """
        SELECT id, ptba_id, parent_id, level_key, code, title, iov, unit,
               responsible, other_actors, amount, funding_source, rf_node_id, sort_order
        FROM ptba_nodes WHERE ptba_id = :pid ORDER BY sort_order, code
        """,
        {"pid": ptba_id},
    )
    return {"items": items, "count": len(items)}


@router.post("/ptba-nodes", status_code=201)
def create_ptba_node(
    payload: PtbaNodeIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    _assert_ptba_in_org(str(payload.ptba_id), user.organization_id)
    nid = str(uuid4())
    db.execute(
        """
        INSERT INTO ptba_nodes (
            id, ptba_id, parent_id, level_key, code, title, iov, unit,
            responsible, other_actors, amount, funding_source, rf_node_id, sort_order
        ) VALUES (
            :id, :ptba, :parent, :level, :code, :title, :iov, :unit,
            :resp, :actors, :amount, :funding, :rf, :sort
        )
        """,
        {
            "id": nid,
            "ptba": str(payload.ptba_id),
            "parent": str(payload.parent_id) if payload.parent_id else None,
            "level": payload.level_key,
            "code": payload.code,
            "title": payload.title,
            "iov": payload.iov,
            "unit": payload.unit,
            "resp": payload.responsible,
            "actors": payload.other_actors,
            "amount": payload.amount,
            "funding": payload.funding_source,
            "rf": str(payload.rf_node_id) if payload.rf_node_id else None,
            "sort": payload.sort_order,
        },
    )
    record_audit(
        organization_id=user.organization_id,
        user_id=user.user_id,
        action="ptba_node.create",
        entity_type="ptba_node",
        entity_id=nid,
        detail={"code": payload.code, "title": payload.title},
    )
    return {"id": nid, **payload.model_dump(mode="json")}
