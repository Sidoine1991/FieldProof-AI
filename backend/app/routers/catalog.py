"""Organizations, donors, conventions, projects.

Caller: main.py include_router(catalog.router, prefix=/api/v1).
No prior file; domain absent from MVP monolith. Tables: organizations,
donors, conventions, projects. Schemas: OrganizationIn, DonorIn,
ConventionIn, ProjectIn. User: "vas propre… architecture comple… demos".
"""

from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException

from app import db
from app.deps import AuthUser, get_current_user, require_admin
from app.schemas import ConventionIn, DonorIn, OrganizationIn, ProjectIn
from app.services.audit import record_audit

router = APIRouter(tags=["catalog"])


@router.get("/organizations")
def list_organizations(
    user: Annotated[AuthUser, Depends(get_current_user)],
) -> dict:
    items = db.fetch_all(
        "SELECT id, code, name, org_type, country_code, created_at "
        "FROM organizations WHERE id = :org ORDER BY name",
        {"org": user.organization_id},
    )
    return {"items": items, "count": len(items)}


@router.post("/organizations", status_code=201)
def create_organization(
    payload: OrganizationIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    if not user.has_any("org_admin"):
        raise HTTPException(status_code=403, detail="org_admin role required")
    oid = str(uuid4())
    db.execute(
        """
        INSERT INTO organizations (id, code, name, org_type, country_code)
        VALUES (:id, :code, :name, :org_type, :country)
        """,
        {
            "id": oid,
            "code": payload.code,
            "name": payload.name,
            "org_type": payload.org_type,
            "country": payload.country_code,
        },
    )
    record_audit(
        organization_id=user.organization_id,
        user_id=user.user_id,
        action="organization.create",
        entity_type="organization",
        entity_id=oid,
        detail={"code": payload.code, "name": payload.name},
    )
    return {"id": oid, **payload.model_dump()}


@router.get("/donors")
def list_donors(
    _user: Annotated[AuthUser, Depends(get_current_user)],
) -> dict:
    items = db.fetch_all("SELECT id, code, name FROM donors ORDER BY name")
    return {"items": items, "count": len(items)}


@router.post("/donors", status_code=201)
def create_donor(
    payload: DonorIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    did = str(uuid4())
    db.execute(
        "INSERT INTO donors (id, code, name) VALUES (:id, :code, :name)",
        {"id": did, "code": payload.code, "name": payload.name},
    )
    record_audit(
        organization_id=user.organization_id,
        user_id=user.user_id,
        action="donor.create",
        entity_type="donor",
        entity_id=did,
        detail={"code": payload.code, "name": payload.name},
    )
    return {"id": did, **payload.model_dump()}


@router.get("/conventions")
def list_conventions(
    user: Annotated[AuthUser, Depends(get_current_user)],
) -> dict:
    items = db.fetch_all(
        "SELECT id, organization_id, donor_id, code, title, start_date, end_date, "
        "amount_total, currency, status, performance_pass_score, "
        "performance_max_score, notes FROM conventions "
        "WHERE organization_id = :org ORDER BY code",
        {"org": user.organization_id},
    )
    return {"items": items, "count": len(items)}


@router.post("/conventions", status_code=201)
def create_convention(
    payload: ConventionIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    cid = str(uuid4())
    org_id = user.organization_id
    db.execute(
        """
        INSERT INTO conventions (
            id, organization_id, donor_id, code, title, start_date, end_date,
            amount_total, currency, status, performance_pass_score,
            performance_max_score, notes
        ) VALUES (
            :id, :org, :donor, :code, :title, :start, :end,
            :amount, :currency, :status, :pass_score, :max_score, :notes
        )
        """,
        {
            "id": cid,
            "org": org_id,
            "donor": str(payload.donor_id) if payload.donor_id else None,
            "code": payload.code,
            "title": payload.title,
            "start": payload.start_date,
            "end": payload.end_date,
            "amount": payload.amount_total,
            "currency": payload.currency,
            "status": payload.status,
            "pass_score": payload.performance_pass_score,
            "max_score": payload.performance_max_score,
            "notes": payload.notes,
        },
    )
    record_audit(
        organization_id=org_id,
        user_id=user.user_id,
        action="convention.create",
        entity_type="convention",
        entity_id=cid,
        detail={"code": payload.code, "title": payload.title},
    )
    data = payload.model_dump(mode="json")
    data["organization_id"] = org_id
    return {"id": cid, **data}


@router.get("/projects")
def list_projects(
    user: Annotated[AuthUser, Depends(get_current_user)],
) -> dict:
    items = db.fetch_all(
        "SELECT id, organization_id, convention_id, org_unit_id, code, title, "
        "description, start_date, end_date, status, sector, location_label "
        "FROM projects WHERE organization_id = :org ORDER BY code",
        {"org": user.organization_id},
    )
    return {"items": items, "count": len(items)}


@router.post("/projects", status_code=201)
def create_project(
    payload: ProjectIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    pid = str(uuid4())
    org_id = user.organization_id
    db.execute(
        """
        INSERT INTO projects (
            id, organization_id, convention_id, org_unit_id, code, title,
            description, start_date, end_date, status, sector, location_label
        ) VALUES (
            :id, :org, :conv, :unit, :code, :title,
            :desc, :start, :end, :status, :sector, :loc
        )
        """,
        {
            "id": pid,
            "org": org_id,
            "conv": str(payload.convention_id) if payload.convention_id else None,
            "unit": str(payload.org_unit_id) if payload.org_unit_id else None,
            "code": payload.code,
            "title": payload.title,
            "desc": payload.description,
            "start": payload.start_date,
            "end": payload.end_date,
            "status": payload.status,
            "sector": payload.sector,
            "loc": payload.location_label,
        },
    )
    record_audit(
        organization_id=org_id,
        user_id=user.user_id,
        action="project.create",
        entity_type="project",
        entity_id=pid,
        detail={"code": payload.code, "title": payload.title},
    )
    data = payload.model_dump(mode="json")
    data["organization_id"] = org_id
    return {"id": pid, **data}
