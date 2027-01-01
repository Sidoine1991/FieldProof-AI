"""Report elaboration: classify, group, draft sections (+ optional LLM).

Caller: routers/admin.py (generate + ai-enrich endpoints).
No prior file. Reads activity/evidence/indicator dicts; writes reports.payload_json.
Plan: Espace Admin FieldProof + pipeline rapports/IA — heuristic, never auto-validates.
"""

from __future__ import annotations

import re
from collections import defaultdict
from typing import Any

CLASSIFY_RULES: list[tuple[str, list[str]]] = [
    ("formation", ["formation", "atelier", "renforcement", "session", "capacit"]),
    ("visite", ["visite", "suivi", "terrain", "mission", "inspection"]),
    ("livraison", ["livraison", "distribution", "remise", "kit", "intrant"]),
    ("contrat", ["contrat", "marché", "accord", "signature"]),
    ("reunion", ["réunion", "reunion", "cadre", "comité", "comite"]),
]


def classify_activity(title: str, description: str | None = None) -> str:
    text = f"{title} {description or ''}".lower()
    for label, keys in CLASSIFY_RULES:
        if any(k in text for k in keys):
            return label
    return "autre"


def group_by_period_and_class(
    activities: list[dict[str, Any]],
) -> dict[str, dict[str, list[dict[str, Any]]]]:
    grouped: dict[str, dict[str, list[dict[str, Any]]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for act in activities:
        date_raw = str(act.get("activity_date") or "")
        period = date_raw[:7] if len(date_raw) >= 7 else "inconnu"
        label = classify_activity(
            str(act.get("title") or ""),
            act.get("description"),
        )
        enriched = {**act, "ai_class": label}
        grouped[period][label].append(enriched)
    return {p: dict(classes) for p, classes in grouped.items()}


def build_indicator_snapshot(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    snapshot = []
    for row in rows:
        target = row.get("target_value")
        actual = row.get("actual_value")
        gap = None
        if target is not None and actual is not None:
            try:
                gap = float(actual) - float(target)
            except (TypeError, ValueError):
                gap = None
        snapshot.append(
            {
                "indicator_id": row.get("id"),
                "code": row.get("code"),
                "name": row.get("name"),
                "unit": row.get("unit"),
                "baseline": row.get("baseline_value"),
                "target": target,
                "actual": actual,
                "gap": gap,
                "period_label": row.get("period_label"),
            }
        )
    return snapshot


def build_citations(
    *,
    activities: list[dict[str, Any]],
    evidences: list[dict[str, Any]],
    indicator_snapshot: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Citation objects (Vecta/ReportsAI-style) — ids + claim fragment."""
    citations: list[dict[str, Any]] = []
    cite_n = 0
    for ev in evidences:
        cite_n += 1
        eid = str(ev.get("id"))
        citations.append(
            {
                "cite_id": f"E{cite_n}",
                "kind": "evidence",
                "ref_id": eid,
                "label": ev.get("file_name") or eid[:8],
                "claim": "Preuve validée retenue pour le réalisé certifié.",
                "activity_id": str(ev.get("activity_id") or "") or None,
            }
        )
    for ind in indicator_snapshot:
        if ind.get("actual") is None:
            continue
        cite_n += 1
        iid = str(ind.get("indicator_id") or ind.get("id") or "")
        citations.append(
            {
                "cite_id": f"I{cite_n}",
                "kind": "indicator",
                "ref_id": iid,
                "label": f"{ind.get('code')} {ind.get('name')}",
                "claim": (
                    f"Réalisé={ind.get('actual')} "
                    f"(cible={ind.get('target')}, période={ind.get('period_label')})."
                ),
                "code": ind.get("code"),
            }
        )
    for act in activities[:12]:
        cite_n += 1
        aid = str(act.get("id"))
        citations.append(
            {
                "cite_id": f"A{cite_n}",
                "kind": "activity",
                "ref_id": aid,
                "label": act.get("title") or aid[:8],
                "claim": "Activité synchronisée sur la période du rapport.",
                "ptba_node_id": str(act.get("ptba_node_id") or "") or None,
            }
        )
    return citations


def _cite_markers(citations: list[dict[str, Any]], kind: str) -> str:
    marks = [c["cite_id"] for c in citations if c.get("kind") == kind]
    if not marks:
        return ""
    return " [" + ", ".join(marks[:8]) + ("…" if len(marks) > 8 else "") + "]"


def _heuristic_summary(
    groups: dict[str, dict[str, list[dict[str, Any]]]],
    evidence_count: int,
    indicator_snapshot: list[dict[str, Any]],
    citations: list[dict[str, Any]] | None = None,
) -> str:
    n_act = sum(len(v) for classes in groups.values() for v in classes.values())
    classes = sorted({c for classes in groups.values() for c in classes.keys()})
    ind_ok = sum(
        1
        for i in indicator_snapshot
        if i.get("actual") is not None
        and i.get("target") is not None
        and float(i["actual"]) >= float(i["target"])
    )
    cites = citations or []
    ev_m = _cite_markers(cites, "evidence")
    ind_m = _cite_markers(cites, "indicator")
    return (
        f"Synthèse heuristique FieldProof : {n_act} activité(s) regroupée(s), "
        f"{evidence_count} preuve(s) validée(s){ev_m}. "
        f"Classes détectées : {', '.join(classes) or 'aucune'}. "
        f"Indicateurs à/au-dessus de la cible : {ind_ok}/{len(indicator_snapshot)}"
        f"{ind_m}. "
        "Texte proposé — à réviser par le S&E avant diffusion."
    )


def _try_llm_summary(
    prompt: str,
    *,
    provider: str | None = None,
    api_key: str | None = None,
    candidates: list[tuple[str, str]] | None = None,
) -> tuple[str | None, str | None]:
    """Return (summary, provider_used). None summary → heuristic."""
    from app.services import llm_client

    msgs = [
        {
            "role": "system",
            "content": (
                "Tu rédiges un résumé M&E concis en français pour un "
                "rapport ONG. Ne valide aucune preuve. N'invente pas de "
                "chiffres. Max 120 mots. Agrégats seulement, pas de PII."
            ),
        },
        {"role": "user", "content": prompt[:4000]},
    ]
    chain: list[tuple[str, str]] = []
    if candidates:
        chain.extend(candidates)
    elif provider and api_key:
        chain.append((provider, api_key))
    if not chain:
        return None, None
    try:
        used, text = llm_client.chat_with_fallback(chain, msgs, max_tokens=220)
        return text, used
    except Exception:
        return None, None


def build_chart_specs(
    *,
    indicator_rows: list[dict[str, Any]],
    indicator_series: list[dict[str, Any]] | None = None,
    finance: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """App-side charts from M&E data (not LLM-generated images)."""
    charts: list[dict[str, Any]] = []

    # Indicator achievement bars (actual vs target)
    labels: list[str] = []
    actuals: list[float] = []
    targets: list[float] = []
    for row in indicator_rows[:12]:
        code = str(row.get("code") or "")
        if not code:
            continue
        try:
            actual = float(row["actual_value"]) if row.get("actual_value") is not None else None
            target = float(row["target_value"]) if row.get("target_value") is not None else None
        except (TypeError, ValueError):
            continue
        if actual is None and target is None:
            continue
        labels.append(code)
        actuals.append(actual if actual is not None else 0.0)
        targets.append(target if target is not None else 0.0)
    if labels:
        charts.append(
            {
                "id": "indicators_actual_target",
                "title": "Indicateurs — réalisé vs cible",
                "type": "bar",
                "labels": labels,
                "series": [
                    {"name": "Réalisé", "values": actuals},
                    {"name": "Cible", "values": targets},
                ],
            }
        )

    # Quarterly series (T1–T4) when available
    if indicator_series:
        # Group by period order
        period_set: list[str] = []
        by_code: dict[str, dict[str, float]] = defaultdict(dict)
        for pt in indicator_series:
            code = str(pt.get("code") or "")
            period = str(pt.get("period_label") or "")
            if not code or not period:
                continue
            try:
                val = float(pt.get("actual_value"))
            except (TypeError, ValueError):
                continue
            by_code[code][period] = val
            if period not in period_set:
                period_set.append(period)
        period_set = sorted(period_set)
        if period_set and by_code:
            series = []
            for code, periods in sorted(by_code.items())[:6]:
                series.append(
                    {
                        "name": code,
                        "values": [periods.get(p, 0.0) for p in period_set],
                    }
                )
            charts.append(
                {
                    "id": "indicators_t1_t4",
                    "title": "Indicateurs — série trimestrielle",
                    "type": "line",
                    "labels": period_set,
                    "series": series,
                }
            )

    if finance:
        planned = float(finance.get("planned") or 0)
        committed = float(finance.get("committed") or 0)
        paid = float(finance.get("paid") or 0)
        currency = str(finance.get("currency") or "EUR")
        if planned or committed or paid:
            charts.append(
                {
                    "id": "finance_execution",
                    "title": f"Finance — prévu / engagé / payé ({currency})",
                    "type": "bar",
                    "labels": ["Prévu", "Engagé", "Payé"],
                    "series": [
                        {
                            "name": currency,
                            "values": [planned, committed, paid],
                        }
                    ],
                }
            )

    return charts


def enrich_report_payload(
    *,
    activities: list[dict[str, Any]],
    evidences: list[dict[str, Any]],
    indicator_rows: list[dict[str, Any]],
    report_meta: dict[str, Any],
    llm_provider: str | None = None,
    llm_api_key: str | None = None,
    llm_candidates: list[tuple[str, str]] | None = None,
    indicator_series: list[dict[str, Any]] | None = None,
    finance: dict[str, Any] | None = None,
) -> dict[str, Any]:
    groups = group_by_period_and_class(activities)
    indicator_snapshot = build_indicator_snapshot(indicator_rows)
    evidence_ids = [str(e.get("id")) for e in evidences]
    citations = build_citations(
        activities=activities,
        evidences=evidences,
        indicator_snapshot=indicator_snapshot,
    )
    cite_by_kind = {
        "evidence": [c for c in citations if c["kind"] == "evidence"],
        "indicator": [c for c in citations if c["kind"] == "indicator"],
        "activity": [c for c in citations if c["kind"] == "activity"],
    }

    tags: list[str] = []
    for classes in groups.values():
        tags.extend(classes.keys())
    ai_tags = sorted(set(tags))

    sections = [
        {
            "key": "contexte",
            "title": "Contexte & période",
            "body": (
                f"Rapport {report_meta.get('report_type', 'activity')} — "
                f"{report_meta.get('period_label', '')}. "
                f"Organisation {report_meta.get('organization_id', '')}. "
                "Sources : activités sync, preuves validated, indicateurs saisis."
            ),
            "citation_ids": [],
        },
        {
            "key": "activites",
            "title": "Activités regroupées",
            "body": _format_groups(groups) + _cite_markers(citations, "activity"),
            "citation_ids": [c["cite_id"] for c in cite_by_kind["activity"]],
        },
        {
            "key": "indicateurs",
            "title": "Tableau de suivi des indicateurs",
            "body": (
                _format_indicators(indicator_snapshot)
                + _cite_markers(citations, "indicator")
            ),
            "rows": indicator_snapshot,
            "citation_ids": [c["cite_id"] for c in cite_by_kind["indicator"]],
        },
        {
            "key": "preuves",
            "title": "Preuves validées (certifiées)",
            "body": (
                f"{len(evidences)} preuve(s) au statut validated"
                f"{_cite_markers(citations, 'evidence')}. "
                "Aucune preuve non validée n'entre dans le réalisé certifié."
            ),
            "evidence_ids": evidence_ids,
            "citation_ids": [c["cite_id"] for c in cite_by_kind["evidence"]],
        },
        {
            "key": "suggestions",
            "title": "Suggestions S&E",
            "body": (
                "Vérifier les classes IA et les citations [E*]/[I*]/[A*], "
                "compléter les écarts d'indicateurs, confirmer les photos retenues "
                "pour le bailleur (HITL obligatoire)."
            ),
            "citation_ids": [],
        },
    ]

    prompt = (
        f"Période={report_meta.get('period_label')}\n"
        f"Tags={ai_tags}\n"
        f"Activités={len(activities)} Preuves validées={len(evidences)}\n"
        f"Citations={len(citations)}\n"
        f"{sections[1]['body'][:1500]}"
    )
    llm, used_provider = _try_llm_summary(
        prompt,
        provider=llm_provider,
        api_key=llm_api_key,
        candidates=llm_candidates,
    )
    ai_mode = "llm" if llm else "heuristic"
    ai_summary = llm or _heuristic_summary(
        groups, len(evidences), indicator_snapshot, citations
    )
    charts = build_chart_specs(
        indicator_rows=indicator_rows,
        indicator_series=indicator_series,
        finance=finance,
    )

    return {
        "version": 3,
        "ai_mode": ai_mode,
        "ai_provider": used_provider if llm else None,
        "ai_tags": ai_tags,
        "ai_summary": ai_summary,
        "groups": {
            period: {
                cls: [
                    {
                        "id": a.get("id"),
                        "title": a.get("title"),
                        "ptba_node_id": a.get("ptba_node_id"),
                    }
                    for a in acts
                ]
                for cls, acts in classes.items()
            }
            for period, classes in groups.items()
        },
        "evidence_ids": evidence_ids,
        "indicator_snapshot": indicator_snapshot,
        "citations": citations,
        "charts": charts,
        "sections": sections,
        "note": "IA propose avec citations ; validation humaine obligatoire.",
    }


def _format_groups(
    groups: dict[str, dict[str, list[dict[str, Any]]]],
) -> str:
    lines: list[str] = []
    for period in sorted(groups.keys()):
        lines.append(f"• {period}")
        for cls, acts in sorted(groups[period].items()):
            titles = ", ".join(str(a.get("title") or "?") for a in acts[:8])
            more = f" (+{len(acts) - 8})" if len(acts) > 8 else ""
            lines.append(f"  - {cls} ({len(acts)}) : {titles}{more}")
    return "\n".join(lines) if lines else "Aucune activité sur la période."


def _format_indicators(snapshot: list[dict[str, Any]]) -> str:
    if not snapshot:
        return "Aucun indicateur renseigné."
    lines = []
    for i in snapshot:
        lines.append(
            f"{i.get('code')} {i.get('name')}: "
            f"cible={i.get('target')} réalisé={i.get('actual')} "
            f"écart={i.get('gap')}"
        )
    return "\n".join(lines)


def parse_import_csv(text: str) -> list[dict[str, str]]:
    lines = [ln.strip() for ln in text.strip().splitlines() if ln.strip()]
    if not lines:
        return []
    headers = [h.strip() for h in _split_csv_line(lines[0])]
    rows = []
    for ln in lines[1:]:
        cols = _split_csv_line(ln)
        row = {
            headers[i]: cols[i] if i < len(cols) else ""
            for i in range(len(headers))
        }
        rows.append(row)
    return rows


def _split_csv_line(line: str) -> list[str]:
    return [
        c.strip().strip('"')
        for c in re.split(r',(?=(?:[^"]*"[^"]*")*[^"]*$)', line)
    ]
