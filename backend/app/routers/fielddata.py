"""Phase 3 field extensions: beneficiaries, attendance, forms, indicator compute.

Caller: main.py include_router(fielddata.router, prefix=/api/v1).
No prior fielddata router. Tables: beneficiaries, attendance,
form_templates, form_submissions, indicator_values.
User: « OK CONINU » Phase 3.
"""

from __future__ import annotations

import json
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query

from app import db
from app.deps import AuthUser, require_admin
# Caller AdminApp BeneficiariesPage → PATCH/DELETE /beneficiaries.
# User: « CONTINU » — tables avec modifier/supprimer si saisie ou import incorrect.
from app.schemas import (
    AttendanceIn,
    BeneficiaryIn,
    BeneficiaryUpdateIn,
    FormSubmissionIn,
    FormTemplateIn,
    IndicatorComputeIn,
)
from app.services import indicators_compute

router = APIRouter(tags=["fielddata"])


@router.get("/beneficiaries")
def list_beneficiaries(
    user: Annotated[AuthUser, Depends(require_admin)],
    project_id: str | None = Query(None),
) -> dict:
    sql = """
        SELECT id, organization_id, project_id, external_code, full_name,
               sex, birth_year, locality, status, notes, created_at
        FROM beneficiaries WHERE organization_id = :org
    """
    params: dict = {"org": user.organization_id}
    if project_id:
        sql += " AND project_id = :proj"
        params["proj"] = project_id
    sql += " ORDER BY full_name"
    items = db.fetch_all(sql, params)
    return {"items": items, "count": len(items)}


@router.post("/beneficiaries", status_code=201)
def create_beneficiary(
    payload: BeneficiaryIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    if str(payload.organization_id) != user.organization_id:
        raise HTTPException(status_code=403, detail="Organization mismatch")
    bid = str(uuid4())
    db.execute(
        """
        INSERT INTO beneficiaries (
            id, organization_id, project_id, external_code, full_name,
            sex, birth_year, locality, status, notes
        ) VALUES (
            :id, :org, :proj, :code, :name, :sex, :by, :loc, :status, :notes
        )
        """,
        {
            "id": bid,
            "org": user.organization_id,
            "proj": str(payload.project_id) if payload.project_id else None,
            "code": payload.external_code,
            "name": payload.full_name,
            "sex": payload.sex,
            "by": payload.birth_year,
            "loc": payload.locality,
            "status": payload.status,
            "notes": payload.notes,
        },
    )
    return {"id": bid, **payload.model_dump(mode="json")}


@router.patch("/beneficiaries/{beneficiary_id}")
def update_beneficiary(
    beneficiary_id: str,
    payload: BeneficiaryUpdateIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    row = db.fetch_one(
        "SELECT * FROM beneficiaries WHERE id = :id AND organization_id = :org",
        {"id": beneficiary_id, "org": user.organization_id},
    )
    if not row:
        raise HTTPException(status_code=404, detail="Beneficiary not found")
    data = payload.model_dump(exclude_unset=True)
    if not data:
        return {"id": beneficiary_id, **{k: row[k] for k in row}}
    sets = ", ".join(f"{k} = :{k}" for k in data)
    db.execute(
        f"UPDATE beneficiaries SET {sets} WHERE id = :id AND organization_id = :org",
        {"id": beneficiary_id, "org": user.organization_id, **data},
    )
    updated = db.fetch_one(
        "SELECT * FROM beneficiaries WHERE id = :id",
        {"id": beneficiary_id},
    )
    return updated or {"id": beneficiary_id, **data}


@router.delete("/beneficiaries/{beneficiary_id}")
def delete_beneficiary(
    beneficiary_id: str,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    row = db.fetch_one(
        "SELECT id FROM beneficiaries WHERE id = :id AND organization_id = :org",
        {"id": beneficiary_id, "org": user.organization_id},
    )
    if not row:
        raise HTTPException(status_code=404, detail="Beneficiary not found")
    db.execute(
        "DELETE FROM attendance WHERE beneficiary_id = :id AND organization_id = :org",
        {"id": beneficiary_id, "org": user.organization_id},
    )
    db.execute(
        "DELETE FROM beneficiaries WHERE id = :id AND organization_id = :org",
        {"id": beneficiary_id, "org": user.organization_id},
    )
    return {"ok": True, "id": beneficiary_id, "status": "deleted"}


@router.delete("/attendance/{attendance_id}")
def delete_attendance(
    attendance_id: str,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    row = db.fetch_one(
        "SELECT id FROM attendance WHERE id = :id AND organization_id = :org",
        {"id": attendance_id, "org": user.organization_id},
    )
    if not row:
        raise HTTPException(status_code=404, detail="Attendance not found")
    db.execute(
        "DELETE FROM attendance WHERE id = :id AND organization_id = :org",
        {"id": attendance_id, "org": user.organization_id},
    )
    return {"ok": True, "id": attendance_id, "status": "deleted"}


@router.get("/attendance")
def list_attendance(
    user: Annotated[AuthUser, Depends(require_admin)],
    activity_id: str | None = Query(None),
) -> dict:
    sql = """
        SELECT a.id, a.organization_id, a.activity_id, a.beneficiary_id,
               a.present, a.role_label, a.notes, a.recorded_at,
               b.full_name AS beneficiary_name
        FROM attendance a
        JOIN beneficiaries b ON b.id = a.beneficiary_id
        WHERE a.organization_id = :org
    """
    params: dict = {"org": user.organization_id}
    if activity_id:
        sql += " AND a.activity_id = :aid"
        params["aid"] = activity_id
    sql += " ORDER BY a.recorded_at DESC"
    items = db.fetch_all(sql, params)
    return {"items": items, "count": len(items)}


@router.post("/attendance", status_code=201)
def create_attendance(
    payload: AttendanceIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    if str(payload.organization_id) != user.organization_id:
        raise HTTPException(status_code=403, detail="Organization mismatch")
    act = db.fetch_one(
        """
        SELECT id FROM activity_realizations
        WHERE id = :id AND organization_id = :org
        """,
        {"id": str(payload.activity_id), "org": user.organization_id},
    )
    if not act:
        raise HTTPException(status_code=404, detail="Activity not found")
    ben = db.fetch_one(
        """
        SELECT id FROM beneficiaries
        WHERE id = :id AND organization_id = :org
        """,
        {"id": str(payload.beneficiary_id), "org": user.organization_id},
    )
    if not ben:
        raise HTTPException(status_code=404, detail="Beneficiary not found")
    aid = str(uuid4())
    try:
        db.execute(
            """
            INSERT INTO attendance (
                id, organization_id, activity_id, beneficiary_id,
                present, role_label, notes
            ) VALUES (
                :id, :org, :act, :ben, :present, :role, :notes
            )
            """,
            {
                "id": aid,
                "org": user.organization_id,
                "act": str(payload.activity_id),
                "ben": str(payload.beneficiary_id),
                "present": 1 if payload.present else 0,
                "role": payload.role_label,
                "notes": payload.notes,
            },
        )
    except Exception as exc:
        raise HTTPException(
            status_code=409, detail="Attendance already recorded"
        ) from exc
    return {"id": aid, **payload.model_dump(mode="json")}


@router.get("/form-templates")
def list_form_templates(
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    items = db.fetch_all(
        """
        SELECT id, organization_id, project_id, code, title, version_label,
               schema_json, is_active, created_at
        FROM form_templates WHERE organization_id = :org
        ORDER BY title
        """,
        {"org": user.organization_id},
    )
    return {"items": items, "count": len(items)}


@router.post("/form-templates", status_code=201)
def create_form_template(
    payload: FormTemplateIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    if str(payload.organization_id) != user.organization_id:
        raise HTTPException(status_code=403, detail="Organization mismatch")
    try:
        json.loads(payload.form_schema)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail="form_schema invalid") from exc
    tid = str(uuid4())
    db.execute(
        """
        INSERT INTO form_templates (
            id, organization_id, project_id, code, title, version_label,
            schema_json, is_active
        ) VALUES (
            :id, :org, :proj, :code, :title, :ver, :schema, :active
        )
        """,
        {
            "id": tid,
            "org": user.organization_id,
            "proj": str(payload.project_id) if payload.project_id else None,
            "code": payload.code,
            "title": payload.title,
            "ver": payload.version_label,
            "schema": payload.form_schema,
            "active": 1 if payload.is_active else 0,
        },
    )
    return {"id": tid, **payload.model_dump(mode="json")}


@router.get("/form-submissions")
def list_form_submissions(
    user: Annotated[AuthUser, Depends(require_admin)],
    template_id: str | None = Query(None),
) -> dict:
    sql = """
        SELECT id, organization_id, template_id, activity_id, beneficiary_id,
               operation_id, payload_json, submitted_at, device_id, sync_status
        FROM form_submissions WHERE organization_id = :org
    """
    params: dict = {"org": user.organization_id}
    if template_id:
        sql += " AND template_id = :tid"
        params["tid"] = template_id
    sql += " ORDER BY submitted_at DESC"
    items = db.fetch_all(sql, params)
    return {"items": items, "count": len(items)}


@router.post("/form-submissions", status_code=201)
def create_form_submission(
    payload: FormSubmissionIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    if str(payload.organization_id) != user.organization_id:
        raise HTTPException(status_code=403, detail="Organization mismatch")
    tpl = db.fetch_one(
        """
        SELECT id FROM form_templates
        WHERE id = :id AND organization_id = :org
        """,
        {"id": str(payload.template_id), "org": user.organization_id},
    )
    if not tpl:
        raise HTTPException(status_code=404, detail="Form template not found")
    try:
        json.loads(payload.payload_json)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail="payload_json invalid") from exc

    if payload.operation_id:
        prior = db.fetch_one(
            "SELECT id FROM form_submissions WHERE operation_id = :op",
            {"op": str(payload.operation_id)},
        )
        if prior:
            return {
                "status": "already_processed",
                "id": prior["id"],
                "operation_id": str(payload.operation_id),
            }

    sid = str(uuid4())
    db.execute(
        """
        INSERT INTO form_submissions (
            id, organization_id, template_id, activity_id, beneficiary_id,
            operation_id, payload_json, submitted_at, device_id, sync_status
        ) VALUES (
            :id, :org, :tpl, :act, :ben, :op, :payload, :sub, :device, 'synced'
        )
        """,
        {
            "id": sid,
            "org": user.organization_id,
            "tpl": str(payload.template_id),
            "act": str(payload.activity_id) if payload.activity_id else None,
            "ben": str(payload.beneficiary_id) if payload.beneficiary_id else None,
            "op": str(payload.operation_id) if payload.operation_id else None,
            "payload": payload.payload_json,
            "sub": payload.submitted_at,
            "device": payload.device_id,
        },
    )
    return {"id": sid, "status": "synced", **payload.model_dump(mode="json")}


@router.post("/indicators/compute")
def compute_indicators(
    payload: IndicatorComputeIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    if str(payload.organization_id) != user.organization_id:
        raise HTTPException(status_code=403, detail="Organization mismatch")
    return indicators_compute.compute_indicators(
        organization_id=user.organization_id,
        period_label=payload.period_label,
        project_id=str(payload.project_id) if payload.project_id else None,
        framework_id=str(payload.framework_id) if payload.framework_id else None,
    )
