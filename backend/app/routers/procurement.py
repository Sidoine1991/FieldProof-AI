"""Procurement / Passation de Marchés (PPM) router.

Supports cooperative, national public procurement (UEMOA/CEMAC/national codes),
and international donor procedures (World Bank, AFD, AfDB, EU, UN) including
prior review / ANO (Avis de Non-Objection) tracking and CSV export.
"""

from __future__ import annotations

import csv
import io
from datetime import date
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app import db
from app.deps import AuthUser, require_admin
from app.services.audit import record_audit

router = APIRouter(
    prefix="/procurement",
    tags=["procurement"],
    dependencies=[Depends(require_admin)],
)

Category = Literal["works", "goods", "services", "consulting"]
MethodCode = Literal["AOO", "AOR", "AMI", "DP", "CF", "DC", "GG"]
AnoStatus = Literal["not_required", "pending", "granted", "refused"]
ProcStatus = Literal[
    "planned",
    "dao_prep",
    "published",
    "evaluating",
    "awarded",
    "contracted",
    "completed",
    "cancelled",
]

PROCUREMENT_METHODS = [
    {
        "code": "AOO",
        "label": "Appel d'Offres Ouvert (AOO / ICB / NCB)",
        "scope": "National & International",
        "description": "Mise en concurrence ouverte pour marchés de travaux, biens ou services au-dessus des seuils.",
    },
    {
        "code": "AOR",
        "label": "Appel d'Offres Restreint (AOR)",
        "scope": "National & Bailleur",
        "description": "Consultation limitée à une liste restreinte de fournisseurs préqualifiés ou spécialisés.",
    },
    {
        "code": "AMI",
        "label": "Appel à Manifestation d'Intérêt (AMI)",
        "scope": "Consultants / Études",
        "description": "Présélection de cabinets ou consultants individuels avant Demande de Propositions (DP).",
    },
    {
        "code": "DP",
        "label": "Demande de Propositions (DP / RFP)",
        "scope": "Prestations intellectuelles",
        "description": "Sélection fondée sur la qualité et le coût (SBQC) ou moindre coût pour missions d'expertise.",
    },
    {
        "code": "CF",
        "label": "Consultation de Fournisseurs / Demande de Prix (CF)",
        "scope": "Coopérative & National",
        "description": "Comparaison d'au moins 3 devis écrits pour achats courants sous le seuil d'appel d'offres.",
    },
    {
        "code": "DC",
        "label": "Demande de Cotation (DC / Shopping)",
        "scope": "Terrain & Coopérative",
        "description": "Procédure simplifiée et rapide pour intrants, petits équipements et prestations locales.",
    },
    {
        "code": "GG",
        "label": "Entente Directe / Gré à Gré (GG)",
        "scope": "Exception encadrée",
        "description": "Procédure dérogatoire exigeant une justification écrite et, selon seuil, l'ANO préalable du bailleur.",
    },
]


class ProcurementCreateIn(BaseModel):
    code: str = Field(..., min_length=2, max_length=64)
    title: str = Field(..., min_length=2, max_length=300)
    category: Category = "goods"
    method: MethodCode = "DC"
    estimated_amount: float = Field(0, ge=0)
    awarded_amount: float | None = Field(None, ge=0)
    currency: str = Field("XOF", min_length=3, max_length=8)
    donor_ano_required: bool = False
    donor_ano_status: AnoStatus = "not_required"
    status: ProcStatus = "planned"
    target_date: str | None = None
    published_at: str | None = None
    awarded_at: str | None = None
    contract_ref: str | None = Field(None, max_length=120)
    supplier_name: str | None = Field(None, max_length=255)
    manual_ref: str | None = Field(None, max_length=255)
    project_id: str | None = None
    convention_id: str | None = None
    ptba_node_id: str | None = None
    notes: str | None = None


class ProcurementPatchIn(BaseModel):
    code: str | None = Field(None, min_length=2, max_length=64)
    title: str | None = Field(None, min_length=2, max_length=300)
    category: Category | None = None
    method: MethodCode | None = None
    estimated_amount: float | None = Field(None, ge=0)
    awarded_amount: float | None = Field(None, ge=0)
    currency: str | None = Field(None, min_length=3, max_length=8)
    donor_ano_required: bool | None = None
    donor_ano_status: AnoStatus | None = None
    status: ProcStatus | None = None
    target_date: str | None = None
    published_at: str | None = None
    awarded_at: str | None = None
    contract_ref: str | None = Field(None, max_length=120)
    supplier_name: str | None = Field(None, max_length=255)
    manual_ref: str | None = Field(None, max_length=255)
    notes: str | None = None


def _clean_date(val: str | None) -> str | None:
    if not val:
        return None
    s = val.strip()
    return s[:10] if s else None


@router.get("/methods")
def list_procurement_methods() -> dict:
    return {"items": PROCUREMENT_METHODS, "count": len(PROCUREMENT_METHODS)}


@router.get("")
def list_procurement_items(
    user: Annotated[AuthUser, Depends(require_admin)],
    status: str | None = Query(None),
    category: str | None = Query(None),
    method: str | None = Query(None),
    donor_ano_status: str | None = Query(None),
    q: str | None = Query(None),
) -> dict:
    sql = (
        "SELECT id, organization_id, project_id, convention_id, ptba_node_id, "
        "code, title, category, method, estimated_amount, awarded_amount, "
        "currency, donor_ano_required, donor_ano_status, status, target_date, "
        "published_at, awarded_at, contract_ref, supplier_name, manual_ref, "
        "notes, created_at, updated_at "
        "FROM procurement_items WHERE organization_id = :org"
    )
    params: dict = {"org": user.organization_id}
    if status:
        sql += " AND status = :status"
        params["status"] = status
    if category:
        sql += " AND category = :category"
        params["category"] = category
    if method:
        sql += " AND method = :method"
        params["method"] = method
    if donor_ano_status:
        sql += " AND donor_ano_status = :ano"
        params["ano"] = donor_ano_status
    if q and q.strip():
        sql += (
            " AND (LOWER(title) LIKE :q OR LOWER(code) LIKE :q "
            "OR LOWER(COALESCE(supplier_name, '')) LIKE :q "
            "OR LOWER(COALESCE(contract_ref, '')) LIKE :q)"
        )
        params["q"] = f"%{q.strip().lower()}%"
    sql += " ORDER BY CASE WHEN target_date IS NULL THEN 1 ELSE 0 END, target_date ASC, created_at DESC"
    rows = db.fetch_all(sql, params)
    for r in rows:
        r["donor_ano_required"] = bool(r.get("donor_ano_required"))
        if r.get("estimated_amount") is not None:
            r["estimated_amount"] = float(r["estimated_amount"])
        if r.get("awarded_amount") is not None:
            r["awarded_amount"] = float(r["awarded_amount"])
    return {"items": rows, "count": len(rows)}


@router.get("/summary")
def procurement_summary(
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    rows = db.fetch_all(
        """
        SELECT category, method, estimated_amount, awarded_amount, currency,
               donor_ano_required, donor_ano_status, status, target_date
        FROM procurement_items WHERE organization_id = :org
        """,
        {"org": user.organization_id},
    )
    today = date.today().isoformat()
    planned_total = 0.0
    awarded_total = 0.0
    savings_total = 0.0
    ano_pending = 0
    overdue = 0
    by_status: dict[str, int] = {}
    by_method: dict[str, int] = {}
    currency = rows[0]["currency"] if rows else "XOF"

    for r in rows:
        est = float(r.get("estimated_amount") or 0)
        awd = float(r["awarded_amount"]) if r.get("awarded_amount") is not None else None
        st = str(r.get("status") or "planned")
        mt = str(r.get("method") or "DC")
        if st != "cancelled":
            planned_total += est
            if awd is not None:
                awarded_total += awd
                savings_total += est - awd
        if r.get("donor_ano_required") and r.get("donor_ano_status") == "pending":
            ano_pending += 1
        tdate = str(r.get("target_date") or "")[:10]
        if tdate and tdate < today and st in ("planned", "dao_prep", "published", "evaluating"):
            overdue += 1
        by_status[st] = by_status.get(st, 0) + 1
        by_method[mt] = by_method.get(mt, 0) + 1

    return {
        "total_count": len(rows),
        "planned_total": round(planned_total, 2),
        "awarded_total": round(awarded_total, 2),
        "savings_total": round(savings_total, 2),
        "ano_pending_count": ano_pending,
        "overdue_count": overdue,
        "currency": currency,
        "by_status": by_status,
        "by_method": by_method,
    }


@router.post("", status_code=201)
def create_procurement_item(
    payload: ProcurementCreateIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    item_id = str(uuid4())
    ano_status = payload.donor_ano_status
    if payload.donor_ano_required and ano_status == "not_required":
        ano_status = "pending"
    elif not payload.donor_ano_required:
        ano_status = "not_required"

    db.execute(
        """
        INSERT INTO procurement_items (
            id, organization_id, project_id, convention_id, ptba_node_id,
            code, title, category, method, estimated_amount, awarded_amount,
            currency, donor_ano_required, donor_ano_status, status,
            target_date, published_at, awarded_at, contract_ref, supplier_name,
            manual_ref, notes
        ) VALUES (
            :id, :org, :proj, :conv, :ptba,
            :code, :title, :cat, :method, :est, :awd,
            :cur, :ano_req, :ano_st, :status,
            :tdate, :pub, :awd_at, :cref, :sup, :mref, :notes
        )
        """,
        {
            "id": item_id,
            "org": user.organization_id,
            "proj": payload.project_id or None,
            "conv": payload.convention_id or None,
            "ptba": payload.ptba_node_id or None,
            "code": payload.code.strip(),
            "title": payload.title.strip(),
            "cat": payload.category,
            "method": payload.method,
            "est": payload.estimated_amount,
            "awd": payload.awarded_amount,
            "cur": payload.currency.upper(),
            "ano_req": 1 if payload.donor_ano_required else 0,
            "ano_st": ano_status,
            "status": payload.status,
            "tdate": _clean_date(payload.target_date),
            "pub": _clean_date(payload.published_at),
            "awd_at": _clean_date(payload.awarded_at),
            "cref": payload.contract_ref,
            "sup": payload.supplier_name,
            "mref": payload.manual_ref,
            "notes": payload.notes,
        },
    )
    record_audit(
        organization_id=user.organization_id,
        user_id=user.user_id,
        action="procurement.create",
        entity_type="procurement_item",
        entity_id=item_id,
        detail={
            "code": payload.code.strip(),
            "title": payload.title.strip(),
            "method": payload.method,
            "estimated_amount": payload.estimated_amount,
            "donor_ano_required": payload.donor_ano_required,
        },
    )
    data = payload.model_dump()
    data["donor_ano_status"] = ano_status
    return {"id": item_id, **data}


@router.patch("/{item_id}")
def update_procurement_item(
    item_id: str,
    payload: ProcurementPatchIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    existing = db.fetch_one(
        "SELECT id, code, status, donor_ano_required, donor_ano_status "
        "FROM procurement_items WHERE id = :id AND organization_id = :org",
        {"id": item_id, "org": user.organization_id},
    )
    if not existing:
        raise HTTPException(status_code=404, detail="Procurement item not found")

    updates: dict = {}
    fields = payload.model_dump(exclude_unset=True)
    for key, val in fields.items():
        if key in ("target_date", "published_at", "awarded_at"):
            updates[key] = _clean_date(val)
        elif key == "donor_ano_required":
            updates[key] = 1 if val else 0
        elif key == "currency" and isinstance(val, str):
            updates[key] = val.upper()
        elif isinstance(val, str):
            updates[key] = val.strip()
        else:
            updates[key] = val

    if updates:
        set_clauses = ", ".join(f"{k} = :{k}" for k in updates)
        set_clauses += ", updated_at = CURRENT_TIMESTAMP"
        updates["id"] = item_id
        updates["org"] = user.organization_id
        db.execute(
            f"UPDATE procurement_items SET {set_clauses} "
            "WHERE id = :id AND organization_id = :org",
            updates,
        )
        record_audit(
            organization_id=user.organization_id,
            user_id=user.user_id,
            action="procurement.update",
            entity_type="procurement_item",
            entity_id=item_id,
            detail={
                "code": existing.get("code"),
                "changed": {k: v for k, v in fields.items()},
            },
        )
    return {"ok": True, "id": item_id, "updated": list(fields.keys())}


@router.delete("/{item_id}")
def delete_procurement_item(
    item_id: str,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    existing = db.fetch_one(
        "SELECT id, code, title FROM procurement_items "
        "WHERE id = :id AND organization_id = :org",
        {"id": item_id, "org": user.organization_id},
    )
    if not existing:
        raise HTTPException(status_code=404, detail="Procurement item not found")
    db.execute(
        "DELETE FROM procurement_items WHERE id = :id AND organization_id = :org",
        {"id": item_id, "org": user.organization_id},
    )
    record_audit(
        organization_id=user.organization_id,
        user_id=user.user_id,
        action="procurement.delete",
        entity_type="procurement_item",
        entity_id=item_id,
        detail={"code": existing.get("code"), "title": existing.get("title")},
    )
    return {"ok": True, "id": item_id}


@router.get("/export")
def export_procurement_csv(
    user: Annotated[AuthUser, Depends(require_admin)],
) -> StreamingResponse:
    rows = db.fetch_all(
        """
        SELECT code, title, category, method, estimated_amount, awarded_amount,
               currency, donor_ano_required, donor_ano_status, status,
               target_date, contract_ref, supplier_name, manual_ref, notes
        FROM procurement_items
        WHERE organization_id = :org
        ORDER BY code
        """,
        {"org": user.organization_id},
    )
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";")
    writer.writerow(
        [
            "Code",
            "Intitulé",
            "Catégorie",
            "Méthode",
            "Montant estimé",
            "Montant attribué",
            "Devise",
            "ANO bailleur requis",
            "Statut ANO",
            "Statut marché",
            "Date cible",
            "Réf. contrat",
            "Attributaire",
            "Réf. manuel",
            "Notes",
        ]
    )
    for r in rows:
        writer.writerow(
            [
                r.get("code") or "",
                r.get("title") or "",
                r.get("category") or "",
                r.get("method") or "",
                r.get("estimated_amount") or 0,
                "" if r.get("awarded_amount") is None else r.get("awarded_amount"),
                r.get("currency") or "XOF",
                "Oui" if r.get("donor_ano_required") else "Non",
                r.get("donor_ano_status") or "",
                r.get("status") or "",
                str(r.get("target_date") or "")[:10],
                r.get("contract_ref") or "",
                r.get("supplier_name") or "",
                r.get("manual_ref") or "",
                (r.get("notes") or "").replace("\n", " "),
            ]
        )
    record_audit(
        organization_id=user.organization_id,
        user_id=user.user_id,
        action="procurement.export_csv",
        entity_type="procurement_item",
        detail={"rows": len(rows)},
    )
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue().encode("utf-8-sig")]),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": 'attachment; filename="fieldproof_ppm_marches.csv"'
        },
    )
