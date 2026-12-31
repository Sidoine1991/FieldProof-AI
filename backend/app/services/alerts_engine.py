"""Scan org data and upsert open alerts (Phase 4).

Caller: routers/intelligence.py POST /alerts/scan.
No prior alerts service. Reads evidences, budgets/payments, indicators,
reports; writes alerts. User: « CONINU » Phase 4.
"""

from __future__ import annotations

from uuid import uuid4

from app import db
from app.services import deliverable_checklist  # Phase 5 P0 DQ+ / livrables


def _upsert(
    org_id: str,
    *,
    severity: str,
    category: str,
    title: str,
    message: str,
    fingerprint: str,
    entity_type: str | None = None,
    entity_id: str | None = None,
) -> str:
    existing = db.fetch_one(
        """
        SELECT id FROM alerts
        WHERE organization_id = :org AND fingerprint = :fp
          AND status IN ('open', 'acknowledged')
        LIMIT 1
        """,
        {"org": org_id, "fp": fingerprint},
    )
    if existing:
        db.execute(
            """
            UPDATE alerts SET message = :msg, severity = :sev, title = :title
            WHERE id = :id
            """,
            {
                "id": existing["id"],
                "msg": message,
                "sev": severity,
                "title": title,
            },
        )
        return existing["id"]
    aid = str(uuid4())
    db.execute(
        """
        INSERT INTO alerts (
            id, organization_id, severity, category, title, message,
            source_kind, entity_type, entity_id, status, fingerprint
        ) VALUES (
            :id, :org, :sev, :cat, :title, :msg, 'scan', :etype, :eid, 'open', :fp
        )
        """,
        {
            "id": aid,
            "org": org_id,
            "sev": severity,
            "cat": category,
            "title": title,
            "msg": message,
            "etype": entity_type,
            "eid": entity_id,
            "fp": fingerprint,
        },
    )
    return aid


def scan_organization(organization_id: str) -> dict:
    created: list[str] = []

    pending = db.fetch_one(
        """
        SELECT COUNT(*) AS n FROM evidences
        WHERE organization_id = :org
          AND review_status IN ('collected', 'needs_info', 'duplicate_suspect')
        """,
        {"org": organization_id},
    )
    n_pending = int((pending or {}).get("n") or 0)
    if n_pending:
        created.append(
            _upsert(
                organization_id,
                severity="warn",
                category="evidence_review",
                title="Preuves en attente de revue",
                message=f"{n_pending} preuve(s) non validées — l'IA ne valide jamais.",
                fingerprint="evidence_pending",
                entity_type="evidences",
            )
        )

    planned = db.fetch_one(
        """
        SELECT COALESCE(SUM(bl.amount_planned), 0) AS planned
        FROM budget_lines bl
        JOIN budget_versions bv ON bv.id = bl.budget_version_id AND bv.is_current = 1
        JOIN budgets b ON b.id = bv.budget_id
        WHERE b.organization_id = :org
        """,
        {"org": organization_id},
    )
    paid = db.fetch_one(
        """
        SELECT COALESCE(SUM(p.amount), 0) AS paid
        FROM payments p
        WHERE p.organization_id = :org AND p.status = 'paid'
        """,
        {"org": organization_id},
    )
    planned_v = float((planned or {}).get("planned") or 0)
    paid_v = float((paid or {}).get("paid") or 0)
    if planned_v > 0 and paid_v / planned_v < 0.25:
        created.append(
            _upsert(
                organization_id,
                severity="info",
                category="finance_execution",
                title="Exécution financière basse",
                message=(
                    f"Payé {paid_v:.0f} / prévu {planned_v:.0f} "
                    f"({paid_v / planned_v * 100:.1f} %). Écart indicatif seulement."
                ),
                fingerprint="finance_low_execution",
                entity_type="budgets",
            )
        )

    gaps = db.fetch_all(
        """
        SELECT i.id, i.code, i.name,
          (SELECT t.target_value FROM indicator_targets t
           WHERE t.indicator_id = i.id ORDER BY t.period_label DESC LIMIT 1) AS target,
          (SELECT v.actual_value FROM indicator_values v
           WHERE v.indicator_id = i.id ORDER BY v.recorded_at DESC LIMIT 1) AS actual
        FROM indicators i
        JOIN results_frameworks f ON f.id = i.framework_id
        WHERE f.organization_id = :org
        """,
        {"org": organization_id},
    )
    under = [
        g
        for g in gaps
        if g.get("target") is not None
        and g.get("actual") is not None
        and float(g["actual"]) < float(g["target"])
    ]
    if under:
        codes = ", ".join(str(g.get("code") or "?") for g in under[:5])
        created.append(
            _upsert(
                organization_id,
                severity="warn",
                category="indicator_gap",
                title="Indicateurs sous cible",
                message=f"{len(under)} indicateur(s) sous cible ({codes}). Heuristique.",
                fingerprint="indicator_under_target",
                entity_type="indicators",
            )
        )

    drafts = db.fetch_one(
        """
        SELECT COUNT(*) AS n FROM reports
        WHERE organization_id = :org AND status = 'draft'
        """,
        {"org": organization_id},
    )
    n_drafts = int((drafts or {}).get("n") or 0)
    if n_drafts:
        created.append(
            _upsert(
                organization_id,
                severity="info",
                category="report_workflow",
                title="Rapports en brouillon",
                message=f"{n_drafts} rapport(s) encore en draft — soumettre en revue.",
                fingerprint="reports_draft",
                entity_type="reports",
            )
        )

    dq = deliverable_checklist.data_quality_anomalies(organization_id)
    if dq["activities_without_evidence"]:
        created.append(
            _upsert(
                organization_id,
                severity="warn",
                category="data_quality",
                title="Activités sans preuve",
                message=(
                    f"{dq['activities_without_evidence']} activité(s) sync "
                    "sans preuve liée."
                ),
                fingerprint="dq_activity_no_evidence",
                entity_type="activity_realizations",
            )
        )
    if dq["activities_without_attendance"]:
        created.append(
            _upsert(
                organization_id,
                severity="info",
                category="data_quality",
                title="Activités sans présence",
                message=(
                    f"{dq['activities_without_attendance']} activité(s) "
                    "sans feuille de présence."
                ),
                fingerprint="dq_activity_no_attendance",
                entity_type="attendance",
            )
        )
    if dq["deliverables_incomplete"]:
        created.append(
            _upsert(
                organization_id,
                severity="warn",
                category="donor_compliance",
                title="Livrables bailleur incomplets",
                message=(
                    f"{dq['deliverables_incomplete']} livrable(s) avec "
                    "pièces manquantes sur la checklist."
                ),
                fingerprint="dq_deliverables_incomplete",
                entity_type="donor_deliverables",
            )
        )

    return {"alert_ids": created, "count": len(created), "data_quality": dq}
