"""Checklist pièces manquantes pour livrables bailleur.

Caller: routers/orgintel.py GET /donor-deliverables/{id}/checklist;
alerts_engine.scan_organization; seed_demo._seed_requirements.
No prior checklist service. Reads deliverable_requirements + evidences /
indicators / reports / payments. User: « FAIS LE » Phase 5 P0.
"""

from __future__ import annotations

from app import db

REQUIREMENT_KEYS = {
    "evidence_validated": "Preuves validées (S&E)",
    "indicator_actual": "Valeurs d’indicateurs saisies",
    "report_approved": "Rapport approuvé / publié",
    "payment_recorded": "Paiements enregistrés (analytique)",
}


def _actual_for_key(org_id: str, key: str, project_id: str | None) -> int:
    params: dict = {"org": org_id}
    if key == "evidence_validated":
        sql = """
            SELECT COUNT(*) AS n FROM evidences
            WHERE organization_id = :org AND review_status = 'validated'
        """
        if project_id:
            sql = """
                SELECT COUNT(*) AS n FROM evidences e
                JOIN activity_realizations a ON a.id = e.activity_id
                WHERE e.organization_id = :org AND e.review_status = 'validated'
                  AND a.project_id = :proj
            """
            params["proj"] = project_id
        return int((db.fetch_one(sql, params) or {}).get("n") or 0)

    if key == "indicator_actual":
        sql = """
            SELECT COUNT(*) AS n FROM indicator_values v
            JOIN indicators i ON i.id = v.indicator_id
            JOIN results_frameworks f ON f.id = i.framework_id
            WHERE f.organization_id = :org
        """
        return int((db.fetch_one(sql, params) or {}).get("n") or 0)

    if key == "report_approved":
        sql = """
            SELECT COUNT(*) AS n FROM reports
            WHERE organization_id = :org AND status IN ('approved', 'published')
        """
        if project_id:
            sql += " AND project_id = :proj"
            params["proj"] = project_id
        return int((db.fetch_one(sql, params) or {}).get("n") or 0)

    if key == "payment_recorded":
        sql = """
            SELECT COUNT(*) AS n FROM payments
            WHERE organization_id = :org AND status = 'paid'
        """
        return int((db.fetch_one(sql, params) or {}).get("n") or 0)

    return 0


def build_checklist(organization_id: str, deliverable_id: str) -> dict | None:
    deliverable = db.fetch_one(
        """
        SELECT id, organization_id, project_id, title, status, due_date, report_type
        FROM donor_deliverables
        WHERE id = :id AND organization_id = :org
        """,
        {"id": deliverable_id, "org": organization_id},
    )
    if not deliverable:
        return None

    reqs = db.fetch_all(
        """
        SELECT id, requirement_key, label, min_count, sort_order
        FROM deliverable_requirements
        WHERE organization_id = :org AND deliverable_id = :did
        ORDER BY sort_order, created_at
        """,
        {"org": organization_id, "did": deliverable_id},
    )
    project_id = deliverable.get("project_id")
    items: list[dict] = []
    missing = 0
    for r in reqs:
        key = str(r["requirement_key"])
        need = int(r.get("min_count") or 1)
        actual = _actual_for_key(organization_id, key, project_id)
        met = actual >= need
        if not met:
            missing += 1
        items.append(
            {
                "id": r["id"],
                "requirement_key": key,
                "label": r["label"],
                "min_count": need,
                "actual_count": actual,
                "met": met,
            }
        )

    return {
        "deliverable": deliverable,
        "items": items,
        "count": len(items),
        "missing_count": missing,
        "ready": missing == 0 and len(items) > 0,
        "disclaimer": (
            "Checklist indicative — la soumission bailleur reste une décision humaine."
        ),
    }


def summarize_org_deliverables(organization_id: str) -> list[dict]:
    """List livrables with checklist counts — batched (no per-row build_checklist)."""
    rows = db.fetch_all(
        """
        SELECT id, title, status, due_date, report_type, donor_label, project_id
        FROM donor_deliverables
        WHERE organization_id = :org
        ORDER BY due_date ASC, created_at DESC
        """,
        {"org": organization_id},
    )
    reqs = db.fetch_all(
        """
        SELECT deliverable_id, requirement_key, min_count
        FROM deliverable_requirements
        WHERE organization_id = :org
        """,
        {"org": organization_id},
    )
    by_deliv: dict[str, list[dict]] = {}
    for r in reqs:
        by_deliv.setdefault(str(r["deliverable_id"]), []).append(r)

    actual_cache: dict[tuple[str, str], int] = {}

    def cached_actual(key: str, project_id: str | None) -> int:
        cache_key = (key, str(project_id or ""))
        if cache_key not in actual_cache:
            actual_cache[cache_key] = _actual_for_key(
                organization_id, key, project_id
            )
        return actual_cache[cache_key]

    out: list[dict] = []
    for row in rows:
        items_reqs = by_deliv.get(str(row["id"]), [])
        missing = 0
        for r in items_reqs:
            need = int(r.get("min_count") or 1)
            if cached_actual(str(r["requirement_key"]), row.get("project_id")) < need:
                missing += 1
        count = len(items_reqs)
        out.append(
            {
                **row,
                "checklist_count": count,
                "checklist_missing": missing,
                "checklist_ready": missing == 0 and count > 0,
            }
        )
    return out


def data_quality_anomalies(organization_id: str) -> dict:
    """Anomalies sync / couverture pour Data Quality Agent+ et alertes."""
    acts_no_ev = db.fetch_one(
        """
        SELECT COUNT(*) AS n FROM activity_realizations a
        WHERE a.organization_id = :org
          AND NOT EXISTS (
            SELECT 1 FROM evidences e
            WHERE e.activity_id = a.id AND e.organization_id = :org
          )
        """,
        {"org": organization_id},
    )
    acts_no_att = db.fetch_one(
        """
        SELECT COUNT(*) AS n FROM activity_realizations a
        WHERE a.organization_id = :org
          AND NOT EXISTS (
            SELECT 1 FROM attendance att WHERE att.activity_id = a.id
          )
        """,
        {"org": organization_id},
    )
    bens = int(
        (
            db.fetch_one(
                "SELECT COUNT(*) AS n FROM beneficiaries WHERE organization_id = :org",
                {"org": organization_id},
            )
            or {}
        ).get("n")
        or 0
    )
    pending_ev = int(
        (
            db.fetch_one(
                """
                SELECT COUNT(*) AS n FROM evidences
                WHERE organization_id = :org
                  AND review_status IN ('collected','needs_info','duplicate_suspect')
                """,
                {"org": organization_id},
            )
            or {}
        ).get("n")
        or 0
    )
    incomplete_deliv = 0
    for row in summarize_org_deliverables(organization_id):
        if row.get("status") in ("planned", "due", "overdue") and int(
            row.get("checklist_missing") or 0
        ):
            incomplete_deliv += 1

    return {
        "activities_without_evidence": int((acts_no_ev or {}).get("n") or 0),
        "activities_without_attendance": int((acts_no_att or {}).get("n") or 0)
        if bens
        else 0,
        "evidences_pending_review": pending_ev,
        "deliverables_incomplete": incomplete_deliv,
        "beneficiaries": bens,
    }
