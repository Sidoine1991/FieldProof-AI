"""Finance analytique: budgets, lignes, engagements, dépenses, paiements.

Caller: main.py include_router(finance.router, prefix=/api/v1).
No prior finance router. Tables: budgets, budget_versions, budget_lines,
commitments, expenses, payments. User: « go » Phase 2.
"""

from __future__ import annotations

from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query

from app import db
from app.deps import AuthUser, require_admin
# Caller: AdminApp FinancePage edit/delete lines. User CONTINU CRUD tables.
from app.schemas import (
    BudgetIn,
    BudgetLineIn,
    BudgetLineUpdateIn,
    CommitmentIn,
    ExpenseIn,
    PaymentIn,
)

router = APIRouter(tags=["finance"], dependencies=[Depends(require_admin)])


@router.get("/budgets")
def list_budgets(user: Annotated[AuthUser, Depends(require_admin)]) -> dict:
    items = db.fetch_all(
        """
        SELECT id, organization_id, project_id, convention_id, year, title,
               currency, status, created_at
        FROM budgets WHERE organization_id = :org ORDER BY year DESC, title
        """,
        {"org": user.organization_id},
    )
    return {"items": items, "count": len(items)}


@router.post("/budgets", status_code=201)
def create_budget(
    payload: BudgetIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    if str(payload.organization_id) != user.organization_id:
        raise HTTPException(status_code=403, detail="Organization mismatch")
    bid = str(uuid4())
    vid = str(uuid4())
    db.execute(
        """
        INSERT INTO budgets (
            id, organization_id, project_id, convention_id, year, title, currency, status
        ) VALUES (:id, :org, :proj, :conv, :year, :title, :currency, :status)
        """,
        {
            "id": bid,
            "org": user.organization_id,
            "proj": str(payload.project_id) if payload.project_id else None,
            "conv": str(payload.convention_id) if payload.convention_id else None,
            "year": payload.year,
            "title": payload.title,
            "currency": payload.currency,
            "status": payload.status,
        },
    )
    # Phase 5 P0: one current version (uq_budget_versions_one_current). User: CONTINU.
    db.execute(
        "UPDATE budget_versions SET is_current = 0 WHERE budget_id = :bid",
        {"bid": bid},
    )
    db.execute(
        """
        INSERT INTO budget_versions (id, budget_id, version_label, is_current, notes)
        VALUES (:id, :bid, 'initial', 1, 'Version initiale')
        """,
        {"id": vid, "bid": bid},
    )
    return {"id": bid, "current_version_id": vid, **payload.model_dump(mode="json")}


@router.get("/budgets/{budget_id}/summary")
def budget_summary(
    budget_id: str,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    budget = db.fetch_one(
        "SELECT * FROM budgets WHERE id = :id AND organization_id = :org",
        {"id": budget_id, "org": user.organization_id},
    )
    if not budget:
        raise HTTPException(status_code=404, detail="Budget not found")

    version = db.fetch_one(
        """
        SELECT * FROM budget_versions
        WHERE budget_id = :bid AND is_current = 1
        ORDER BY created_at DESC LIMIT 1
        """,
        {"bid": budget_id},
    )
    if not version:
        return {"budget": budget, "version": None, "lines": [], "totals": {}}

    lines = db.fetch_all(
        """
        SELECT bl.*,
          COALESCE((
            SELECT SUM(c.amount) FROM commitments c
            WHERE c.budget_line_id = bl.id AND c.status != 'cancelled'
          ), 0) AS committed,
          COALESCE((
            SELECT SUM(e.amount) FROM expenses e
            WHERE e.budget_line_id = bl.id AND e.status != 'void'
          ), 0) AS expended,
          COALESCE((
            SELECT SUM(p.amount) FROM payments p
            JOIN expenses e ON e.id = p.expense_id
            WHERE e.budget_line_id = bl.id AND p.status = 'paid'
          ), 0) AS paid
        FROM budget_lines bl
        WHERE bl.budget_version_id = :vid
        ORDER BY bl.sort_order, bl.code
        """,
        {"vid": version["id"]},
    )
    planned = sum(float(x.get("amount_planned") or 0) for x in lines)
    committed = sum(float(x.get("committed") or 0) for x in lines)
    expended = sum(float(x.get("expended") or 0) for x in lines)
    paid = sum(float(x.get("paid") or 0) for x in lines)
    return {
        "budget": budget,
        "version": version,
        "lines": lines,
        "totals": {
            "planned": planned,
            "committed": committed,
            "expended": expended,
            "paid": paid,
            "commitment_rate_pct": (committed / planned * 100) if planned else None,
            "payment_rate_pct": (paid / planned * 100) if planned else None,
            "balance_vs_commitments": planned - committed,
        },
        "note": "Finance analytique — pas une comptabilité en partie double.",
    }


def _line_in_org(line_id: str, org_id: str) -> bool:
    row = db.fetch_one(
        """
        SELECT bl.id FROM budget_lines bl
        JOIN budget_versions bv ON bv.id = bl.budget_version_id
        JOIN budgets b ON b.id = bv.budget_id
        WHERE bl.id = :lid AND b.organization_id = :org
        """,
        {"lid": line_id, "org": org_id},
    )
    return row is not None


@router.post("/budget-lines", status_code=201)
def create_budget_line(
    payload: BudgetLineIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    ver = db.fetch_one(
        """
        SELECT bv.id FROM budget_versions bv
        JOIN budgets b ON b.id = bv.budget_id
        WHERE bv.id = :vid AND b.organization_id = :org
        """,
        {"vid": str(payload.budget_version_id), "org": user.organization_id},
    )
    if not ver:
        raise HTTPException(status_code=404, detail="Budget version not found")
    if payload.ptba_node_id:
        ptba = db.fetch_one(
            """
            SELECT n.id FROM ptba_nodes n
            JOIN ptbas p ON p.id = n.ptba_id
            WHERE n.id = :nid AND p.organization_id = :org
            """,
            {"nid": str(payload.ptba_node_id), "org": user.organization_id},
        )
        if not ptba:
            raise HTTPException(status_code=400, detail="ptba_node_id hors organisation")
    lid = str(uuid4())
    db.execute(
        """
        INSERT INTO budget_lines (
            id, budget_version_id, ptba_node_id, code, title, nature,
            amount_planned, currency, sort_order
        ) VALUES (
            :id, :vid, :ptba, :code, :title, :nature, :amount, :currency, :sort
        )
        """,
        {
            "id": lid,
            "vid": str(payload.budget_version_id),
            "ptba": str(payload.ptba_node_id) if payload.ptba_node_id else None,
            "code": payload.code,
            "title": payload.title,
            "nature": payload.nature,
            "amount": payload.amount_planned,
            "currency": payload.currency,
            "sort": payload.sort_order,
        },
    )
    return {"id": lid, **payload.model_dump(mode="json")}


@router.patch("/budget-lines/{line_id}")
def update_budget_line(
    line_id: str,
    payload: BudgetLineUpdateIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    if not _line_in_org(line_id, user.organization_id):
        raise HTTPException(status_code=404, detail="Budget line not found")
    data = payload.model_dump(exclude_unset=True)
    if not data:
        row = db.fetch_one("SELECT * FROM budget_lines WHERE id = :id", {"id": line_id})
        return row or {"id": line_id}
    sets = ", ".join(f"{k} = :{k}" for k in data)
    db.execute(
        f"UPDATE budget_lines SET {sets} WHERE id = :id",
        {"id": line_id, **data},
    )
    row = db.fetch_one("SELECT * FROM budget_lines WHERE id = :id", {"id": line_id})
    return row or {"id": line_id, **data}


@router.delete("/budget-lines/{line_id}")
def delete_budget_line(
    line_id: str,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    if not _line_in_org(line_id, user.organization_id):
        raise HTTPException(status_code=404, detail="Budget line not found")
    # Cascade related finance rows for this line (org-scoped via line check).
    db.execute(
        """
        DELETE FROM payments WHERE expense_id IN (
          SELECT id FROM expenses WHERE budget_line_id = :id
        ) OR commitment_id IN (
          SELECT id FROM commitments WHERE budget_line_id = :id
        )
        """,
        {"id": line_id},
    )
    db.execute("DELETE FROM expenses WHERE budget_line_id = :id", {"id": line_id})
    db.execute("DELETE FROM commitments WHERE budget_line_id = :id", {"id": line_id})
    db.execute("DELETE FROM budget_lines WHERE id = :id", {"id": line_id})
    return {"ok": True, "id": line_id, "status": "deleted"}


@router.post("/commitments", status_code=201)
def create_commitment(
    payload: CommitmentIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    if str(payload.organization_id) != user.organization_id:
        raise HTTPException(status_code=403, detail="Organization mismatch")
    if not _line_in_org(str(payload.budget_line_id), user.organization_id):
        raise HTTPException(status_code=404, detail="Budget line not found")
    cid = str(uuid4())
    db.execute(
        """
        INSERT INTO commitments (
            id, organization_id, budget_line_id, title, amount, currency,
            committed_at, status, notes
        ) VALUES (
            :id, :org, :line, :title, :amount, :currency, :at, :status, :notes
        )
        """,
        {
            "id": cid,
            "org": user.organization_id,
            "line": str(payload.budget_line_id),
            "title": payload.title,
            "amount": payload.amount,
            "currency": payload.currency,
            "at": payload.committed_at,
            "status": payload.status,
            "notes": payload.notes,
        },
    )
    return {"id": cid, **payload.model_dump(mode="json")}


@router.post("/expenses", status_code=201)
def create_expense(
    payload: ExpenseIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    if str(payload.organization_id) != user.organization_id:
        raise HTTPException(status_code=403, detail="Organization mismatch")
    if not _line_in_org(str(payload.budget_line_id), user.organization_id):
        raise HTTPException(status_code=404, detail="Budget line not found")
    if payload.commitment_id:
        comm = db.fetch_one(
            """
            SELECT id FROM commitments
            WHERE id = :id AND organization_id = :org AND budget_line_id = :line
            """,
            {
                "id": str(payload.commitment_id),
                "org": user.organization_id,
                "line": str(payload.budget_line_id),
            },
        )
        if not comm:
            raise HTTPException(status_code=400, detail="commitment_id invalide")
    if payload.activity_id:
        act = db.fetch_one(
            """
            SELECT id FROM activity_realizations
            WHERE id = :id AND organization_id = :org
            """,
            {"id": str(payload.activity_id), "org": user.organization_id},
        )
        if not act:
            raise HTTPException(status_code=400, detail="activity_id invalide")
    eid = str(uuid4())
    db.execute(
        """
        INSERT INTO expenses (
            id, organization_id, budget_line_id, commitment_id, activity_id,
            title, amount, currency, expense_date, status, notes
        ) VALUES (
            :id, :org, :line, :comm, :act, :title, :amount, :currency,
            :edate, :status, :notes
        )
        """,
        {
            "id": eid,
            "org": user.organization_id,
            "line": str(payload.budget_line_id),
            "comm": str(payload.commitment_id) if payload.commitment_id else None,
            "act": str(payload.activity_id) if payload.activity_id else None,
            "title": payload.title,
            "amount": payload.amount,
            "currency": payload.currency,
            "edate": payload.expense_date,
            "status": payload.status,
            "notes": payload.notes,
        },
    )
    return {"id": eid, **payload.model_dump(mode="json")}


@router.post("/payments", status_code=201)
def create_payment(
    payload: PaymentIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    if str(payload.organization_id) != user.organization_id:
        raise HTTPException(status_code=403, detail="Organization mismatch")
    if not payload.expense_id:
        raise HTTPException(status_code=400, detail="expense_id required")
    exp = db.fetch_one(
        """
        SELECT id, commitment_id FROM expenses
        WHERE id = :id AND organization_id = :org
        """,
        {"id": str(payload.expense_id), "org": user.organization_id},
    )
    if not exp:
        raise HTTPException(status_code=404, detail="Expense not found")
    if payload.commitment_id:
        if str(payload.commitment_id) != str(exp.get("commitment_id") or ""):
            raise HTTPException(status_code=400, detail="commitment_id mismatch")
    pid = str(uuid4())
    db.execute(
        """
        INSERT INTO payments (
            id, organization_id, expense_id, commitment_id, amount, currency,
            paid_at, status, notes
        ) VALUES (
            :id, :org, :exp, :comm, :amount, :currency, :paid, :status, :notes
        )
        """,
        {
            "id": pid,
            "org": user.organization_id,
            "exp": str(payload.expense_id),
            "comm": str(payload.commitment_id)
            if payload.commitment_id
            else exp.get("commitment_id"),
            "amount": payload.amount,
            "currency": payload.currency,
            "paid": payload.paid_at,
            "status": payload.status,
            "notes": payload.notes,
        },
    )
    return {"id": pid, **payload.model_dump(mode="json")}


@router.get("/execution-overview")
def execution_overview(
    user: Annotated[AuthUser, Depends(require_admin)],
    project_id: str | None = Query(None),
) -> dict:
    params: dict = {"org": user.organization_id}
    act_sql = (
        "SELECT COUNT(*) AS n FROM activity_realizations WHERE organization_id = :org"
    )
    if project_id:
        act_sql += " AND project_id = :proj"
        params["proj"] = project_id
    row = db.fetch_one(act_sql, params) or {"n": 0}
    activities = int(row["n"])

    planned_sql = """
        SELECT COALESCE(SUM(bl.amount_planned), 0) AS planned
        FROM budget_lines bl
        JOIN budget_versions bv ON bv.id = bl.budget_version_id AND bv.is_current = 1
        JOIN budgets b ON b.id = bv.budget_id
        WHERE b.organization_id = :org
    """
    pay_sql = """
        SELECT COALESCE(SUM(p.amount), 0) AS paid
        FROM payments p
        JOIN expenses e ON e.id = p.expense_id
        JOIN budget_lines bl ON bl.id = e.budget_line_id
        JOIN budget_versions bv ON bv.id = bl.budget_version_id AND bv.is_current = 1
        JOIN budgets b ON b.id = bv.budget_id
        WHERE p.organization_id = :org AND p.status = 'paid'
          AND b.organization_id = :org
    """
    money_params: dict = {"org": user.organization_id}
    if project_id:
        planned_sql += " AND b.project_id = :proj"
        pay_sql += " AND b.project_id = :proj"
        money_params["proj"] = project_id

    pay = db.fetch_one(pay_sql, money_params)
    planned = db.fetch_one(planned_sql, money_params)
    planned_v = float(planned["planned"]) if planned else 0
    paid_v = float(pay["paid"]) if pay else 0
    # Called by AdminApp FinancePage (overview.currency).
    cur_row = db.fetch_one(
        """
        SELECT currency FROM budgets
        WHERE organization_id = :org
        ORDER BY year DESC LIMIT 1
        """,
        {"org": user.organization_id},
    )
    return {
        "activities_count": activities,
        "budget_planned": planned_v,
        "payments_paid": paid_v,
        "currency": str((cur_row or {}).get("currency") or "EUR"),
        "financial_execution_pct": (paid_v / planned_v * 100) if planned_v else None,
        "note": (
            "Comparaison indicative. Un écart finance > physique n'implique pas "
            "automatiquement une mauvaise gestion."
        ),
    }
