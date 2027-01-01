"""Five traceable AI assistants (heuristic, never absolute facts).

Caller: routers/intelligence.py POST /ai/assistants/{key}/run.
No prior assistants module. Reads org metrics; returns structured
response with sources/period/limits/confidence. User: « CONINU » Phase 4.
"""

from __future__ import annotations

from typing import Any, Callable

from app import db

ASSISTANTS = {
    "project_analyst": "Analyse de projet",
    "reporting_assistant": "Aide au reporting",
    "risk_detection": "Détection de risques",
    "data_quality": "Qualité des données",
    "recommendation_engine": "Recommandations",
}

DISCLAIMER = (
    "Suggestion FieldProof à partir des données disponibles — à vérifier. "
    "Une personne doit valider avant toute décision."
)


def _resolve_scope(
    org_id: str, project_id: str | None, convention_id: str | None
) -> dict[str, Any]:
    """Load convention + projet affecté — agents renseignent selon ce périmètre."""
    scope: dict[str, Any] = {
        "convention": None,
        "project": None,
        "project_ids": [],
    }
    if project_id:
        proj = db.fetch_one(
            """
            SELECT id, code, title, convention_id, status, sector, location_label
            FROM projects WHERE id = :id AND organization_id = :org
            """,
            {"id": project_id, "org": org_id},
        )
        if proj:
            scope["project"] = proj
            scope["project_ids"] = [proj["id"]]
            if not convention_id and proj.get("convention_id"):
                convention_id = str(proj["convention_id"])
    if convention_id:
        conv = db.fetch_one(
            """
            SELECT id, code, title, status, start_date, end_date,
                   amount_total, currency
            FROM conventions WHERE id = :id AND organization_id = :org
            """,
            {"id": convention_id, "org": org_id},
        )
        scope["convention"] = conv
        if conv and not scope["project_ids"]:
            rows = db.fetch_all(
                """
                SELECT id FROM projects
                WHERE organization_id = :org AND convention_id = :cid
                """,
                {"org": org_id, "cid": convention_id},
            )
            scope["project_ids"] = [r["id"] for r in rows]
    return scope


def _scope_label(scope: dict[str, Any]) -> str:
    parts: list[str] = []
    if scope.get("convention"):
        c = scope["convention"]
        parts.append(f"convention {c.get('code')} — {c.get('title')}")
    if scope.get("project"):
        p = scope["project"]
        parts.append(f"projet {p.get('code')} — {p.get('title')}")
    return " | ".join(parts) if parts else "organisation (tous projets)"


def _counts(
    org_id: str,
    project_id: str | None = None,
    project_ids: list[str] | None = None,
) -> dict[str, Any]:
    params: dict = {"org": org_id}
    act_sql = (
        "SELECT COUNT(*) AS n FROM activity_realizations WHERE organization_id = :org"
    )
    ids = list(project_ids or [])
    if project_id:
        ids = [project_id]
    if len(ids) == 1:
        act_sql += " AND project_id = :proj"
        params["proj"] = ids[0]
    elif ids:
        placeholders = ", ".join(f":ap{i}" for i in range(len(ids)))
        act_sql += f" AND project_id IN ({placeholders})"
        for i, pid in enumerate(ids):
            params[f"ap{i}"] = pid
    acts = int((db.fetch_one(act_sql, params) or {}).get("n") or 0)
    ev_params: dict = {"org": org_id}
    ev_sql = """
        SELECT COUNT(*) AS total,
          SUM(CASE WHEN e.review_status = 'validated' THEN 1 ELSE 0 END) AS validated,
          SUM(CASE WHEN e.review_status IN ('collected','needs_info') THEN 1 ELSE 0 END)
            AS pending
        FROM evidences e
        WHERE e.organization_id = :org
    """
    if ids:
        placeholders = ", ".join(f":p{i}" for i in range(len(ids)))
        ev_sql += (
            " AND e.activity_id IN (SELECT id FROM activity_realizations "
            f"WHERE organization_id = :org AND project_id IN ({placeholders}))"
        )
        for i, pid in enumerate(ids):
            ev_params[f"p{i}"] = pid
    ev = db.fetch_one(ev_sql, ev_params) or {}
    planned = db.fetch_one(
        """
        SELECT COALESCE(SUM(bl.amount_planned), 0) AS planned
        FROM budget_lines bl
        JOIN budget_versions bv ON bv.id = bl.budget_version_id AND bv.is_current = 1
        JOIN budgets b ON b.id = bv.budget_id
        WHERE b.organization_id = :org
        """,
        {"org": org_id},
    )
    paid = db.fetch_one(
        """
        SELECT COALESCE(SUM(amount), 0) AS paid FROM payments
        WHERE organization_id = :org AND status = 'paid'
        """,
        {"org": org_id},
    )
    bens = db.fetch_one(
        "SELECT COUNT(*) AS n FROM beneficiaries WHERE organization_id = :org",
        {"org": org_id},
    )
    return {
        "activities": acts,
        "evidences_total": int(ev.get("total") or 0),
        "evidences_validated": int(ev.get("validated") or 0),
        "evidences_pending": int(ev.get("pending") or 0),
        "budget_planned": float((planned or {}).get("planned") or 0),
        "payments_paid": float((paid or {}).get("paid") or 0),
        "beneficiaries": int((bens or {}).get("n") or 0),
    }


def _pack(
    assistant_key: str,
    period_label: str | None,
    answer: str,
    sources: list[str],
    limits: list[str],
    confidence: float,
    metrics: dict[str, Any],
    *,
    mode: str = "heuristic",
    ai_provider: str | None = None,
) -> dict[str, Any]:
    return {
        "assistant_key": assistant_key,
        "assistant_label": ASSISTANTS[assistant_key],
        "answer": answer,
        "sources": sources,
        "period_label": period_label,
        "limits": limits,
        "confidence": round(min(max(confidence, 0.0), 0.95), 2),
        "disclaimer": DISCLAIMER,
        "metrics_snapshot": metrics,
        "mode": mode,
        "ai_provider": ai_provider,
    }


def run_project_analyst(
    org_id: str,
    period_label: str | None,
    query: str | None,
    project_id: str | None,
    convention_id: str | None = None,
) -> dict:
    scope = _resolve_scope(org_id, project_id, convention_id)
    scope_txt = _scope_label(scope)
    m = _counts(org_id, project_id, scope.get("project_ids") or None)
    rate = (
        m["evidences_validated"] / m["evidences_total"]
        if m["evidences_total"]
        else None
    )
    answer = (
        f"Périmètre : {scope_txt}. "
        f"Sur la période {period_label or 'N/A'} : {m['activities']} activité(s) sync, "
        f"{m['beneficiaries']} bénéficiaire(s), "
        f"{m['evidences_validated']}/{m['evidences_total']} preuves validées"
        + (f" ({rate * 100:.0f} %)." if rate is not None else ".")
        + (f" Question : {query}" if query else "")
    )
    return _pack(
        "project_analyst",
        period_label,
        answer,
        ["activity_realizations", "evidences", "beneficiaries"],
        ["Pas de triangulation GPS/satellite", "Données démo possibles"],
        0.55 if m["activities"] else 0.25,
        m,
    )


def run_reporting_assistant(
    org_id: str,
    period_label: str | None,
    query: str | None,
    project_id: str | None,
    convention_id: str | None = None,
    user_id: str | None = None,
) -> dict:
    # P1 Reporting Agent — brouillon + citations ; données selon convention/projet.
    from app.services import report_ai

    scope = _resolve_scope(org_id, project_id, convention_id)
    scope_txt = _scope_label(scope)
    m = _counts(org_id, project_id, scope.get("project_ids") or None)
    drafts = db.fetch_one(
        "SELECT COUNT(*) AS n FROM reports WHERE organization_id = :org AND status='draft'",
        {"org": org_id},
    )
    n_draft = int((drafts or {}).get("n") or 0)

    act_params: dict = {"org": org_id}
    act_sql = """
        SELECT id, title, description, activity_date, ptba_node_id, project_id
        FROM activity_realizations
        WHERE organization_id = :org
    """
    pids = scope.get("project_ids") or ([] if not project_id else [project_id])
    if pids:
        ph = ", ".join(f":a{i}" for i in range(len(pids)))
        act_sql += f" AND project_id IN ({ph})"
        for i, pid in enumerate(pids):
            act_params[f"a{i}"] = pid
    act_sql += " ORDER BY activity_date DESC LIMIT 40"
    acts = db.fetch_all(act_sql, act_params)

    ev_params: dict = {"org": org_id}
    ev_sql = """
        SELECT e.id, e.activity_id, e.file_name, e.review_status
        FROM evidences e
        WHERE e.organization_id = :org AND e.review_status = 'validated'
    """
    if pids:
        ph = ", ".join(f":e{i}" for i in range(len(pids)))
        ev_sql += (
            " AND e.activity_id IN (SELECT id FROM activity_realizations "
            f"WHERE organization_id = :org AND project_id IN ({ph}))"
        )
        for i, pid in enumerate(pids):
            ev_params[f"e{i}"] = pid
    ev_sql += " ORDER BY e.captured_at DESC LIMIT 40"
    evs = db.fetch_all(ev_sql, ev_params)

    # Caller: routers/intelligence.py run_assistant → run_reporting_assistant.
    # Avoid `:period IS NULL` — Postgres AmbiguousParameter on typed binds ($1).
    # User: « Impossible de joindre l’API » (500 SQL on reporting_assistant/run).
    ind_params: dict = {"org": org_id}
    ind_sql = """
        SELECT i.id, i.code, i.name, i.unit, i.baseline_value,
               t.target_value, v.actual_value, v.period_label
        FROM indicators i
        JOIN results_frameworks f ON f.id = i.framework_id
        LEFT JOIN indicator_targets t ON t.indicator_id = i.id AND t.period_label = '2026'
        LEFT JOIN indicator_values v ON v.indicator_id = i.id
    """
    if period_label:
        ind_sql += (
            " AND (v.period_label = :period OR v.period_label LIKE :period_like"
            " OR v.id IS NULL)"
        )
        ind_params["period"] = period_label
        ind_params["period_like"] = f"{period_label}%"
    ind_sql += " WHERE f.organization_id = :org"
    conv = scope.get("convention")
    if conv:
        ind_sql += " AND (f.convention_id = :cid OR f.convention_id IS NULL)"
        ind_params["cid"] = str(conv["id"])
    if project_id or (scope.get("project") and scope["project"].get("id")):
        pid = project_id or scope["project"]["id"]
        ind_sql += " AND (f.project_id = :fproj OR f.project_id IS NULL)"
        ind_params["fproj"] = str(pid)
    ind_sql += " ORDER BY i.code LIMIT 40"
    inds = db.fetch_all(ind_sql, ind_params)
    # Normalize indicator rows for snapshot (id + target/actual keys)
    ind_rows = [
        {
            "id": r["id"],
            "code": r.get("code"),
            "name": r.get("name"),
            "unit": r.get("unit"),
            "baseline_value": r.get("baseline_value"),
            "target_value": r.get("target_value"),
            "actual_value": r.get("actual_value"),
            "period_label": r.get("period_label") or period_label,
        }
        for r in inds
    ]
    snapshot = report_ai.build_indicator_snapshot(ind_rows)
    citations = report_ai.build_citations(
        activities=acts, evidences=evs, indicator_snapshot=snapshot
    )
    from app.services import user_llm_keys

    llm_cands = (
        user_llm_keys.list_llm_candidates(user_id)
        if user_id
        else user_llm_keys.list_server_fallback_candidates()
    )
    draft = report_ai.enrich_report_payload(
        activities=acts,
        evidences=evs,
        indicator_rows=ind_rows,
        report_meta={
            "organization_id": org_id,
            "project_id": project_id
            or (scope["project"]["id"] if scope.get("project") else None),
            "convention_id": (conv["id"] if conv else convention_id),
            "report_type": "quarterly",
            "period_label": period_label or "N/A",
        },
        llm_candidates=llm_cands,
    )
    answer = (
        f"Périmètre : {scope_txt}. Brouillon rapport {period_label or ''} — "
        f"{m['evidences_validated']} preuve(s) validée(s), "
        f"{n_draft} brouillon(s) en base, "
        f"{len(citations)} citation(s). "
        f"{draft.get('ai_summary', '')} "
        "Structure : contexte · activités · indicateurs · écarts · annexes preuves."
    )
    if query:
        answer += f" Question : {query}"
    ai_mode = str(draft.get("ai_mode") or "heuristic")
    ai_provider = draft.get("ai_provider")
    conf = 0.62 if citations else 0.4
    if ai_mode == "llm":
        conf = min(0.78 if citations else 0.55, 0.9)
    packed = _pack(
        "reporting_assistant",
        period_label,
        answer,
        ["reports", "evidences", "indicator_values", "activity_realizations"],
        [
            "Ne remplace pas la revue S&E",
            "Citations heuristiques — vérifier chaque ref_id",
            "Sections à éditer manuellement avant diffusion bailleur",
        ],
        conf,
        {
            **m,
            "reports_draft": n_draft,
            "citations_count": len(citations),
            "ai_mode": ai_mode,
            "ai_provider": ai_provider,
            "llm_candidates": [p for p, _ in llm_cands],
        },
        mode=ai_mode,
        ai_provider=str(ai_provider) if ai_provider else None,
    )
    packed["citations"] = citations
    packed["draft_sections"] = draft.get("sections") or []
    packed["ai_summary"] = draft.get("ai_summary")
    packed["charts"] = draft.get("charts") or []
    return packed


def run_risk_detection(
    org_id: str,
    period_label: str | None,
    query: str | None,
    project_id: str | None,
    convention_id: str | None = None,
) -> dict:
    scope = _resolve_scope(org_id, project_id, convention_id)
    m = _counts(org_id, project_id, scope.get("project_ids") or None)
    risks: list[str] = []
    if m["evidences_pending"] > 0:
        risks.append(f"{m['evidences_pending']} preuves non validées")
    if m["budget_planned"] and m["payments_paid"] / m["budget_planned"] < 0.2:
        risks.append("exécution financière < 20 % du prévu")
    if m["activities"] == 0:
        risks.append("aucune activité synchronisée")
    answer = (
        "Risques heuristiques détectés : " + "; ".join(risks)
        if risks
        else "Aucun signal de risque fort sur les métriques disponibles."
    )
    return _pack(
        "risk_detection",
        period_label,
        answer,
        ["evidences", "payments", "budgets", "activity_realizations"],
        ["Pas de score de risque certifié", "Faux positifs possibles"],
        0.45 if risks else 0.35,
        m,
    )


def run_data_quality(
    org_id: str,
    period_label: str | None,
    query: str | None,
    project_id: str | None,
    convention_id: str | None = None,
) -> dict:
    # Caller: intelligence.run_assistant. Phase 5 P0 DQ+. User: « CONTINU ».
    from app.services import deliverable_checklist

    m = _counts(org_id, project_id)
    no_gps = db.fetch_one(
        """
        SELECT COUNT(*) AS n FROM activity_realizations
        WHERE organization_id = :org AND (latitude IS NULL OR longitude IS NULL)
        """,
        {"org": org_id},
    )
    n_gps = int((no_gps or {}).get("n") or 0)
    no_ptba = db.fetch_one(
        """
        SELECT COUNT(*) AS n FROM activity_realizations
        WHERE organization_id = :org AND ptba_node_id IS NULL
        """,
        {"org": org_id},
    )
    dq = deliverable_checklist.data_quality_anomalies(org_id)
    issues = []
    if n_gps:
        issues.append(f"{n_gps} activité(s) sans GPS")
    if int((no_ptba or {}).get("n") or 0):
        issues.append(f"{(no_ptba or {}).get('n')} sans PTBA")
    if m["evidences_pending"]:
        issues.append(f"{m['evidences_pending']} preuves en revue")
    if dq["activities_without_evidence"]:
        issues.append(f"{dq['activities_without_evidence']} activité(s) sans preuve")
    if dq["activities_without_attendance"]:
        issues.append(
            f"{dq['activities_without_attendance']} activité(s) sans présence"
        )
    if dq["deliverables_incomplete"]:
        issues.append(
            f"{dq['deliverables_incomplete']} livrable(s) pièces manquantes"
        )
    answer = (
        "Qualité données : " + "; ".join(issues)
        if issues
        else "Aucun défaut majeur détecté sur l'échantillon courant."
    )
    return _pack(
        "data_quality",
        period_label,
        answer,
        [
            "activity_realizations",
            "evidences",
            "attendance",
            "deliverable_requirements",
        ],
        [
            "Heuristique — pas de certitude photo/GPS",
            "Checklist bailleur indicative",
        ],
        0.6 if not issues else 0.52,
        {**m, "activities_without_gps": n_gps, **dq},
    )


def run_recommendation_engine(
    org_id: str,
    period_label: str | None,
    query: str | None,
    project_id: str | None,
    convention_id: str | None = None,
) -> dict:
    scope = _resolve_scope(org_id, project_id, convention_id)
    m = _counts(org_id, project_id, scope.get("project_ids") or None)
    recs: list[str] = []
    if m["evidences_pending"]:
        recs.append("Traiter la file de revue preuves avant publication.")
    if m["activities"] and m["beneficiaries"] == 0:
        recs.append("Lier les sessions à des bénéficiaires / présences.")
    if m["budget_planned"] and m["payments_paid"] == 0:
        recs.append("Saisir les paiements pour croiser physique/financier.")
    if not recs:
        recs.append("Maintenir le rythme de sync et recalculer les indicateurs.")
    answer = "Recommandations : " + " · ".join(recs)
    return _pack(
        "recommendation_engine",
        period_label,
        answer,
        ["evidences", "beneficiaries", "payments", "indicators"],
        ["Conseils génériques — adapter au contexte pays/bailleur"],
        0.4,
        m,
    )


_RUNNERS: dict[str, Callable[..., dict]] = {
    "project_analyst": run_project_analyst,
    "reporting_assistant": run_reporting_assistant,
    "risk_detection": run_risk_detection,
    "data_quality": run_data_quality,
    "recommendation_engine": run_recommendation_engine,
}


def run_assistant(
    assistant_key: str,
    organization_id: str,
    period_label: str | None = None,
    query: str | None = None,
    project_id: str | None = None,
    convention_id: str | None = None,
    user_id: str | None = None,
) -> dict:
    if assistant_key not in _RUNNERS:
        raise KeyError(assistant_key)
    runner = _RUNNERS[assistant_key]
    if assistant_key == "reporting_assistant":
        return runner(
            organization_id,
            period_label,
            query,
            project_id,
            convention_id,
            user_id,
        )
    return runner(
        organization_id, period_label, query, project_id, convention_id
    )
