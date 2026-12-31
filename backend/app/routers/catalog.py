"""Organizations, donors, conventions, projects.

Caller: main.py include_router(catalog.router, prefix=/api/v1).
No prior file; domain absent from MVP monolith. Tables: organizations,
donors, conventions, projects. Schemas: OrganizationIn, DonorIn,
ConventionIn, ProjectIn. User: "vas propre… architecture comple… demos".
"""

from uuid import uuid4

from fastapi import APIRouter, Query

from app import db
from app.schemas import ConventionIn, DonorIn, OrganizationIn, ProjectIn

router = APIRouter(tags=["catalog"])


@router.get("/organizations")
def list_organizations() -> dict:
    items = db.fetch_all(
        "SELECT id, code, name, org_type, country_code, created_at "
        "FROM organizations ORDER BY name"
    )
    return {"items": items, "count": len(items)}


@router.post("/organizations", status_code=201)
def create_organization(payload: OrganizationIn) -> dict:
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
    return {"id": oid, **payload.model_dump()}


@router.get("/donors")
def list_donors() -> dict:
    items = db.fetch_all("SELECT id, code, name FROM donors ORDER BY name")
    return {"items": items, "count": len(items)}


@router.post("/donors", status_code=201)
def create_donor(payload: DonorIn) -> dict:
    did = str(uuid4())
    db.execute(
        "INSERT INTO donors (id, code, name) VALUES (:id, :code, :name)",
        {"id": did, "code": payload.code, "name": payload.name},
    )
    return {"id": did, **payload.model_dump()}


@router.get("/conventions")
def list_conventions(organization_id: str | None = Query(None)) -> dict:
    sql = (
        "SELECT id, organization_id, donor_id, code, title, start_date, end_date, "
        "amount_total, currency, status, performance_pass_score, "
        "performance_max_score, notes FROM conventions"
    )
    params: dict = {}
    if organization_id:
        sql += " WHERE organization_id = :org"
        params["org"] = organization_id
    sql += " ORDER BY code"
    items = db.fetch_all(sql, params)
    return {"items": items, "count": len(items)}


@router.post("/conventions", status_code=201)
def create_convention(payload: ConventionIn) -> dict:
    cid = str(uuid4())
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
            "org": str(payload.organization_id),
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
    return {"id": cid, **payload.model_dump(mode="json")}


@router.get("/projects")
def list_projects(organization_id: str | None = Query(None)) -> dict:
    sql = (
        "SELECT id, organization_id, convention_id, org_unit_id, code, title, "
        "description, start_date, end_date, status, sector, location_label "
        "FROM projects"
    )
    params: dict = {}
    if organization_id:
        sql += " WHERE organization_id = :org"
        params["org"] = organization_id
    sql += " ORDER BY code"
    items = db.fetch_all(sql, params)
    return {"items": items, "count": len(items)}


@router.post("/projects", status_code=201)
def create_project(payload: ProjectIn) -> dict:
    pid = str(uuid4())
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
            "org": str(payload.organization_id),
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
    return {"id": pid, **payload.model_dump(mode="json")}
