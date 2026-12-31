"""Organization Intelligence — réponses aux 8 questions produit.

Caller: routers/orgintel.py GET /organization-intelligence.
No prior org intelligence service. Reads conventions, projects, activities,
evidences, budgets/payments, indicators, reports, alerts, donor_deliverables,
community_feedback. User: « oui vas » après repositionnement ChatGPT.
"""

from __future__ import annotations

from app import db


def build_org_intelligence(organization_id: str) -> dict | None:
    """Caller: orgintel.get_organization_intelligence. Returns None if org missing."""
    org = db.fetch_one(
        "SELECT id, code, name, org_type, country_code FROM organizations WHERE id = :id",
        {"id": organization_id},
    )
    if not org:
        return None
    conventions = db.fetch_all(
        """
        SELECT c.id, c.code, c.title, c.status, c.start_date, c.end_date,
               c.amount_total, c.currency, d.name AS donor_name
        FROM conventions c
        LEFT JOIN donors d ON d.id = c.donor_id
        WHERE c.organization_id = :org
        ORDER BY c.start_date DESC
        """,
        {"org": organization_id},
    )
    projects = db.fetch_all(
        """
        SELECT id, code, title, status, start_date, end_date, convention_id
        FROM projects WHERE organization_id = :org ORDER BY title
        """,
        {"org": organization_id},
    )
    planned_activities = db.fetch_one(
        """
        SELECT COUNT(*) AS n FROM ptba_nodes n
        JOIN ptbas p ON p.id = n.ptba_id
        WHERE p.organization_id = :org AND n.level_key = 'activity'
        """,
        {"org": organization_id},
    )
    realized = db.fetch_one(
        """
        SELECT COUNT(*) AS n FROM activity_realizations
        WHERE organization_id = :org
        """,
        {"org": organization_id},
    )
    evidences = db.fetch_one(
        """
        SELECT COUNT(*) AS total,
          SUM(CASE WHEN review_status = 'validated' THEN 1 ELSE 0 END) AS validated,
          SUM(CASE WHEN review_status IN ('collected','needs_info','duplicate_suspect')
              THEN 1 ELSE 0 END) AS pending
        FROM evidences WHERE organization_id = :org
        """,
        {"org": organization_id},
    ) or {}
    planned_budget = db.fetch_one(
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
        SELECT COALESCE(SUM(amount), 0) AS paid FROM payments
        WHERE organization_id = :org AND status = 'paid'
        """,
        {"org": organization_id},
    )
    present = db.fetch_one(
        """
        SELECT COUNT(DISTINCT beneficiary_id) AS n FROM attendance
        WHERE organization_id = :org AND present = 1
        """,
        {"org": organization_id},
    )
    target_sum = db.fetch_one(
        """
        SELECT COALESCE(SUM(t.target_value), 0) AS target
        FROM indicator_targets t
        JOIN indicators i ON i.id = t.indicator_id
        JOIN results_frameworks f ON f.id = i.framework_id
        WHERE f.organization_id = :org
        """,
        {"org": organization_id},
    )
    actual_sum = db.fetch_one(
        """
        SELECT COALESCE(SUM(v.actual_value), 0) AS actual
        FROM indicator_values v
        JOIN indicators i ON i.id = v.indicator_id
        JOIN results_frameworks f ON f.id = i.framework_id
        WHERE f.organization_id = :org
        """,
        {"org": organization_id},
    )

    n_planned_act = float((planned_activities or {}).get("n") or 0)
    n_realized = float((realized or {}).get("n") or 0)
    budget_planned = float((planned_budget or {}).get("planned") or 0)
    budget_paid = float((paid or {}).get("paid") or 0)
    target_v = float((target_sum or {}).get("target") or 0)
    actual_v = float((actual_sum or {}).get("actual") or 0)
    beneficiaries_present = float((present or {}).get("n") or 0)

    if target_v > 0:
        physical_pct = actual_v / target_v * 100
        physical_basis = "indicator_actual_vs_target"
    elif n_planned_act > 0:
        physical_pct = n_realized / n_planned_act * 100
        physical_basis = "activities_realized_vs_ptba_nodes"
    else:
        physical_pct = None
        physical_basis = "insufficient_data"

    financial_pct = (budget_paid / budget_planned * 100) if budget_planned else None

    gap_note = None
    if physical_pct is not None and financial_pct is not None:
        if financial_pct - physical_pct > 15:
            gap_note = (
                "L’exécution financière progresse plus vite que le physique. "
                "À analyser (coûts avancés, coûts partagés, ou retard terrain) — "
                "pas une conclusion automatique de mauvaise gestion."
            )
        elif physical_pct - financial_pct > 15:
            gap_note = (
                "Le physique avance plus vite que les paiements enregistrés. "
                "Vérifier la saisie des dépenses / décalages de trésorerie."
            )

    open_alerts = db.fetch_all(
        """
        SELECT id, severity, category, title, message, status
        FROM alerts
        WHERE organization_id = :org AND status IN ('open', 'acknowledged')
        ORDER BY created_at DESC LIMIT 10
        """,
        {"org": organization_id},
    )
    deliverables = db.fetch_all(
        """
        SELECT id, title, due_date, status, donor_label, report_type
        FROM donor_deliverables
        WHERE organization_id = :org
        ORDER BY due_date ASC LIMIT 20
        """,
        {"org": organization_id},
    )
    feedback_open = db.fetch_one(
        """
        SELECT COUNT(*) AS n FROM community_feedback
        WHERE organization_id = :org AND status IN ('open', 'in_progress')
        """,
        {"org": organization_id},
    )

    decisions: list[str] = []
    pending_ev = int(evidences.get("pending") or 0)
    if pending_ev:
        decisions.append(f"Traiter {pending_ev} preuve(s) en attente de revue S&E.")
    if gap_note:
        decisions.append(
            "Analyser l’écart physique / financier avec le responsable projet."
        )
    drafts = db.fetch_one(
        "SELECT COUNT(*) AS n FROM reports WHERE organization_id = :org AND status='draft'",
        {"org": organization_id},
    )
    if int((drafts or {}).get("n") or 0):
        decisions.append("Faire avancer les brouillons de rapports dans le workflow.")
    if int((feedback_open or {}).get("n") or 0):
        decisions.append(
            f"Répondre à {int(feedback_open['n'])} retour(s) communautaire(s) ouverts."
        )
    overdue = [
        d for d in deliverables if str(d.get("status")) in ("due", "overdue", "planned")
    ]
    if overdue:
        decisions.append(f"Préparer {len(overdue)} livrable(s) bailleur à échéance.")
    if not decisions:
        decisions.append("Maintenir le rythme de sync terrain et le recalcul d’indicateurs.")

    return {
        "organization": org,
        "positioning": (
            "Intelligent Project & Organization Management — "
            "pilotage, pas ERP comptable."
        ),
        "questions": {
            "q1_projects_funding": {
                "conventions": conventions,
                "projects": projects,
                "summary": f"{len(projects)} projet(s), {len(conventions)} convention(s).",
            },
            "q2_planned": {
                "ptba_activity_nodes": int(n_planned_act),
                "indicator_target_sum": target_v,
                "summary": f"{int(n_planned_act)} activité(s) PTBA planifiée(s).",
            },
            "q3_realized": {
                "activity_realizations": int(n_realized),
                "beneficiaries_present": int(beneficiaries_present),
                "indicator_actual_sum": actual_v,
                "summary": (
                    f"{int(n_realized)} réalisation(s) sync · "
                    f"{int(beneficiaries_present)} bénéficiaire(s) présents."
                ),
            },
            "q4_budget_execution": {
                "planned": budget_planned,
                "paid": budget_paid,
                "financial_execution_pct": financial_pct,
                "summary": (
                    f"Payé {budget_paid:.0f} / prévu {budget_planned:.0f}"
                    + (
                        f" ({financial_pct:.1f} %)."
                        if financial_pct is not None
                        else "."
                    )
                ),
            },
            "q5_verified_evidence": {
                "evidences_total": int(evidences.get("total") or 0),
                "evidences_validated": int(evidences.get("validated") or 0),
                "evidences_pending": pending_ev,
                "summary": (
                    f"{int(evidences.get('validated') or 0)}/"
                    f"{int(evidences.get('total') or 0)} preuves validées."
                ),
            },
            "q6_results": {
                "physical_execution_pct": physical_pct,
                "physical_basis": physical_basis,
                "indicator_target_sum": target_v,
                "indicator_actual_sum": actual_v,
                "summary": (
                    f"Exécution physique ≈ {physical_pct:.1f} % ({physical_basis})."
                    if physical_pct is not None
                    else "Données physiques insuffisantes."
                ),
            },
            "q7_risks": {
                "open_alerts": open_alerts,
                "physical_vs_financial_note": gap_note,
                "summary": (
                    f"{len(open_alerts)} alerte(s) ouverte(s)."
                    + (f" {gap_note}" if gap_note else "")
                ),
            },
            "q8_decisions_now": {
                "recommended_actions": decisions,
                "summary": decisions[0] if decisions else "Rien d’urgent détecté.",
            },
        },
        "donor_deliverables": deliverables,
        "community_feedback_open": int((feedback_open or {}).get("n") or 0),
        "disclaimer": (
            "Synthèse indicative. Les écarts physique/financier n’impliquent pas "
            "automatiquement une mauvaise gestion. Validation humaine requise."
        ),
    }
