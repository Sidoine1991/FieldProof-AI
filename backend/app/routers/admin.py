"""Admin HQ endpoints: dashboard, review, imports, reports+AI.

Caller: main.py include_router(admin.router, prefix=/api/v1/admin).
Tables: activity_realizations, evidences, indicators, reports, conventions,
projects, ptbas, frameworks. User: logo/dashboard/import orientation.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse

from app import db
from app.config import is_sqlite
from app.deps import AuthUser, require_admin
from app.schemas import (
    EvidenceReviewIn,
    ImportPayloadIn,
    IndicatorActualUpdateIn,
    ReportGenerateIn,
)
from app.services import report_ai, user_llm_keys
from app.services import storage as object_storage

# Caller: main.py include_router; dashboard month query needs is_sqlite.
# User: « Failed to fetch difficuké de charger le tableau de bord admin »

router = APIRouter(tags=["admin"], dependencies=[Depends(require_admin)])


def _count(sql: str, params: dict | None = None) -> int:
    row = db.fetch_one(sql, params or {})
    if not row:
        return 0
    return int(next(iter(row.values())))


@router.get("/dashboard")
def admin_dashboard(user: Annotated[AuthUser, Depends(require_admin)]) -> dict:
    organization_id = user.organization_id
    org_filter = " WHERE organization_id = :org"
    params: dict = {"org": organization_id}

    activities = _count(
        f"SELECT COUNT(*) AS n FROM activity_realizations{org_filter}", params
    )
    evidences_total = _count(
        f"SELECT COUNT(*) AS n FROM evidences{org_filter}", params
    )
    pending_review = _count(
        "SELECT COUNT(*) AS n FROM evidences WHERE review_status IN "
        "('collected', 'duplicate_suspect') AND organization_id = :org",
        params,
    )
    validated = _count(
        "SELECT COUNT(*) AS n FROM evidences WHERE review_status = 'validated' "
        "AND organization_id = :org",
        params,
    )
    projects = _count(f"SELECT COUNT(*) AS n FROM projects{org_filter}", params)
    conventions = _count(
        f"SELECT COUNT(*) AS n FROM conventions{org_filter}", params
    )
    ptbas = _count(f"SELECT COUNT(*) AS n FROM ptbas{org_filter}", params)
    reports_draft = _count(
        "SELECT COUNT(*) AS n FROM reports WHERE status = 'draft' "
        "AND organization_id = :org",
        params,
    )
    indicators = _count(
        "SELECT COUNT(*) AS n FROM indicators i "
        "JOIN results_frameworks f ON f.id = i.framework_id "
        "WHERE f.organization_id = :org",
        params,
    )

    recent = db.fetch_all(
        """
        SELECT id, title, activity_date, review_status, sync_status, organization_id
        FROM activity_realizations
        WHERE organization_id = :org
        ORDER BY server_received_at DESC LIMIT 8
        """,
        params,
    )

    evidence_by_status = db.fetch_all(
        """
        SELECT review_status AS status, COUNT(*) AS n
        FROM evidences WHERE organization_id = :org
        GROUP BY review_status ORDER BY n DESC
        """,
        params,
    )

    recent_evidences = db.fetch_all(
        """
        SELECT e.id, e.file_name, e.mime_type, e.review_status, e.captured_at,
               e.latitude, e.longitude, e.storage_key, a.title AS activity_title
        FROM evidences e
        LEFT JOIN activity_realizations a ON a.id = e.activity_id
        WHERE e.organization_id = :org
        ORDER BY e.server_received_at DESC
        LIMIT 12
        """,
        params,
    )
    evidence_cards = []
    for ev in recent_evidences:
        has_file = _evidence_file_available(ev.get("storage_key"), ev.get("file_name"))
        evidence_cards.append(
            {
                **{k: ev[k] for k in ev.keys() if k != "storage_key"},
                "has_file": has_file,
                "preview_url": (
                    f"/api/v1/admin/evidences/{ev['id']}/file" if has_file else None
                ),
            }
        )

    indicator_items = _indicator_rows_for_org(organization_id)
    indicator_bars = []
    for row in indicator_items[:8]:
        target = row.get("target_value")
        actual = row.get("actual_value")
        pct = row.get("achievement_pct")
        if pct is None and target not in (None, 0) and actual is not None:
            try:
                pct = round(100.0 * float(actual) / float(target), 1)
            except (TypeError, ValueError, ZeroDivisionError):
                pct = None
        indicator_bars.append(
            {
                "code": row.get("code"),
                "name": row.get("name"),
                "unit": row.get("unit"),
                "target": target,
                "actual": actual,
                "pct": pct,
                "status": (
                    "on_track"
                    if pct is not None and float(pct) >= 90
                    else "watch"
                    if pct is not None and float(pct) >= 70
                    else "shortfall"
                    if pct is not None
                    else "unknown"
                ),
                "rag": (
                    "green"
                    if pct is not None and float(pct) >= 90
                    else "amber"
                    if pct is not None and float(pct) >= 70
                    else "red"
                    if pct is not None
                    else "grey"
                ),
            }
        )

    finance = db.fetch_one(
        """
        SELECT
          COALESCE(SUM(bl.amount_planned), 0) AS planned,
          COALESCE((
            SELECT SUM(c.amount) FROM commitments c
            JOIN budget_lines bl2 ON bl2.id = c.budget_line_id
            JOIN budget_versions bv2 ON bv2.id = bl2.budget_version_id AND bv2.is_current = 1
            JOIN budgets b2 ON b2.id = bv2.budget_id
            WHERE b2.organization_id = :org AND c.status != 'cancelled'
          ), 0) AS committed,
          COALESCE((
            SELECT SUM(p.amount) FROM payments p
            WHERE p.organization_id = :org AND p.status = 'paid'
          ), 0) AS paid,
          COALESCE((
            SELECT b3.currency FROM budgets b3
            WHERE b3.organization_id = :org
            ORDER BY b3.year DESC LIMIT 1
          ), 'EUR') AS currency
        FROM budget_lines bl
        JOIN budget_versions bv ON bv.id = bl.budget_version_id AND bv.is_current = 1
        JOIN budgets b ON b.id = bv.budget_id
        WHERE b.organization_id = :org
        """,
        params,
    ) or {"planned": 0, "committed": 0, "paid": 0, "currency": "EUR"}

    # Postgres rejects COALESCE(timestamp, '') — use dialect-safe month bucket.
    month_expr = (
        "strftime('%Y-%m', activity_date)"
        if is_sqlite
        else "to_char(activity_date, 'YYYY-MM')"
    )
    activities_by_month = db.fetch_all(
        f"""
        SELECT {month_expr} AS month,
               COUNT(*) AS n
        FROM activity_realizations
        WHERE organization_id = :org
          AND activity_date IS NOT NULL
        GROUP BY {month_expr}
        ORDER BY month DESC
        LIMIT 6
        """,
        params,
    )
    activities_by_month = list(reversed(activities_by_month))
    active_conv = db.fetch_one(
        """
        SELECT code, title FROM conventions
        WHERE organization_id = :org AND status = 'active'
        ORDER BY start_date DESC LIMIT 1
        """,
        params,
    )
    active_proj = db.fetch_one(
        """
        SELECT code, title FROM projects
        WHERE organization_id = :org AND status = 'active'
        ORDER BY start_date DESC LIMIT 1
        """,
        params,
    )

    return {
        "kpis": {
            "activities": activities,
            "evidences_total": evidences_total,
            "evidences_pending_review": pending_review,
            "evidences_validated": validated,
            "projects": projects,
            "conventions": conventions,
            "ptbas": ptbas,
            "indicators": indicators,
            "reports_draft": reports_draft,
        },
        "charts": {
            "evidence_by_status": [
                {"status": r["status"], "count": int(r["n"] or 0)}
                for r in evidence_by_status
            ],
            "indicators": indicator_bars,
            "activities_by_month": [
                {"month": r["month"], "count": int(r["n"] or 0)}
                for r in activities_by_month
                if r.get("month")
            ],
            "finance": {
                "planned": float(finance.get("planned") or 0),
                "committed": float(finance.get("committed") or 0),
                "paid": float(finance.get("paid") or 0),
                "currency": str(finance.get("currency") or "EUR"),
            },
        },
        "scope": {
            "convention": active_conv,
            "project": active_proj,
            "note": (
                "Couleurs indicateurs : vert si ≥ 90 % de la cible, "
                "ambre si ≥ 70 %, rouge en dessous (seuils courants S&E)."
            ),
        },
        "recent_evidences": evidence_cards,
        "alerts": [
            {
                "level": "warn" if pending_review else "ok",
                "message": (
                    f"{pending_review} preuve(s) en attente de revue S&E"
                    if pending_review
                    else "Aucune preuve en attente de revue"
                ),
            }
        ],
        "recent_activities": recent,
    }


@router.get("/evidences")
def list_admin_evidences(
    user: Annotated[AuthUser, Depends(require_admin)],
    status: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
) -> dict:
    sql = (
        "SELECT e.id, e.activity_id, e.organization_id, e.file_name, e.mime_type, "
        "e.size_bytes, e.content_sha256, e.captured_at, e.review_status, "
        "e.duplicate_of, e.latitude, e.longitude, e.server_received_at, "
        "e.storage_key, a.title AS activity_title "
        "FROM evidences e "
        "LEFT JOIN activity_realizations a ON a.id = e.activity_id "
        "WHERE e.organization_id = :org"
    )
    params: dict = {"limit": limit, "org": user.organization_id}
    if status:
        sql += " AND e.review_status = :status"
        params["status"] = status
    sql += " ORDER BY e.server_received_at DESC LIMIT :limit"
    raw = db.fetch_all(sql, params)
    items = []
    for ev in raw:
        has_file = _evidence_file_available(ev.get("storage_key"), ev.get("file_name"))
        items.append(
            {
                **{k: ev[k] for k in ev.keys() if k != "storage_key"},
                "has_file": has_file,
                "preview_url": (
                    f"/api/v1/admin/evidences/{ev['id']}/file" if has_file else None
                ),
            }
        )
    return {"items": items, "count": len(items)}


def _pack_evidence_path(file_name: str | None) -> Path | None:
    """Fallback for PMSF demo files shipped in the image under docs/."""
    if not file_name:
        return None
    name = Path(str(file_name)).name
    here = Path(__file__).resolve()
    for root in (
        here.parents[3] / "docs" / "demo_paix_du_monde" / "10_preuves",
        here.parents[2] / "docs" / "demo_paix_du_monde" / "10_preuves",
    ):
        candidate = (root / name).resolve()
        try:
            if candidate.is_file() and str(candidate).startswith(str(root.resolve())):
                return candidate
        except OSError:
            continue
    return None


def _evidence_file_available(storage_key: object, file_name: object) -> bool:
    key = str(storage_key) if storage_key else ""
    if key and object_storage.exists(key):
        return True
    return _pack_evidence_path(str(file_name) if file_name else None) is not None


@router.get("/evidences/{evidence_id}/file")
def get_evidence_file(
    evidence_id: str,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> FileResponse:
    row = db.fetch_one(
        """
        SELECT id, organization_id, storage_key, mime_type, file_name
        FROM evidences WHERE id = :id
        """,
        {"id": evidence_id},
    )
    if not row or row.get("organization_id") != user.organization_id:
        raise HTTPException(status_code=404, detail="Evidence not found")
    key = row.get("storage_key")
    path = None
    if key and object_storage.exists(str(key)):
        path = object_storage.resolve_path(str(key))
    else:
        path = _pack_evidence_path(row.get("file_name"))
    if path is None:
        raise HTTPException(status_code=404, detail="Fichier preuve introuvable")
    return FileResponse(
        path,
        media_type=str(row.get("mime_type") or "application/octet-stream"),
        filename=str(row.get("file_name") or "evidence"),
    )


@router.post("/evidences/{evidence_id}/review")
def review_evidence(
    evidence_id: str,
    payload: EvidenceReviewIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    existing = db.fetch_one(
        "SELECT id, review_status, organization_id FROM evidences WHERE id = :id",
        {"id": evidence_id},
    )
    if not existing or existing.get("organization_id") != user.organization_id:
        raise HTTPException(status_code=404, detail="Evidence not found")
    db.execute(
        "UPDATE evidences SET review_status = :st WHERE id = :id",
        {"st": payload.review_status, "id": evidence_id},
    )
    db.execute(
        """
        INSERT INTO audit_events (
            id, organization_id, user_id, action, entity_type, entity_id, detail_json
        ) VALUES (:id, :org, :uid, 'evidence.review', 'evidence', :eid, :detail)
        """,
        {
            "id": str(uuid4()),
            "org": user.organization_id,
            "uid": user.user_id,
            "eid": evidence_id,
            "detail": json.dumps(
                {"review_status": payload.review_status, "notes": payload.notes}
            ),
        },
    )
    return {
        "id": evidence_id,
        "review_status": payload.review_status,
        "previous": existing.get("review_status"),
        "notes": payload.notes,
    }


@router.patch("/indicators/{indicator_id}/actual")
def update_indicator_actual(
    indicator_id: str,
    payload: IndicatorActualUpdateIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    """Correct a mistyped/imported realized value for a period."""
    ind = db.fetch_one(
        """
        SELECT i.id FROM indicators i
        JOIN results_frameworks f ON f.id = i.framework_id
        WHERE i.id = :id AND f.organization_id = :org
        """,
        {"id": indicator_id, "org": user.organization_id},
    )
    if not ind:
        raise HTTPException(status_code=404, detail="Indicator not found")
    existing = db.fetch_one(
        """
        SELECT id FROM indicator_values
        WHERE indicator_id = :ind AND period_label = :period
        ORDER BY recorded_at DESC LIMIT 1
        """,
        {"ind": indicator_id, "period": payload.period_label},
    )
    if existing:
        db.execute(
            """
            UPDATE indicator_values
            SET actual_value = :actual, notes = :notes, source_kind = 'manual_correction'
            WHERE id = :id
            """,
            {
                "actual": payload.actual_value,
                "notes": payload.notes,
                "id": existing["id"],
            },
        )
        return {
            "id": existing["id"],
            "indicator_id": indicator_id,
            "period_label": payload.period_label,
            "actual_value": payload.actual_value,
            "updated": True,
        }
    vid = str(uuid4())
    db.execute(
        """
        INSERT INTO indicator_values (
            id, indicator_id, period_label, actual_value, is_cumulative,
            source_kind, notes
        ) VALUES (
            :id, :ind, :period, :actual, 1, 'manual_correction', :notes
        )
        """,
        {
            "id": vid,
            "ind": indicator_id,
            "period": payload.period_label,
            "actual": payload.actual_value,
            "notes": payload.notes,
        },
    )
    return {
        "id": vid,
        "indicator_id": indicator_id,
        "period_label": payload.period_label,
        "actual_value": payload.actual_value,
        "updated": False,
    }


@router.get("/indicator-tracking")
def indicator_tracking(
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    organization_id = user.organization_id
    sql = """
        SELECT i.id, i.code, i.name, i.unit, i.baseline_value, i.baseline_year,
               i.max_score, f.name AS framework_name, f.organization_id,
               (
                 SELECT t.target_value FROM indicator_targets t
                 WHERE t.indicator_id = i.id
                 ORDER BY t.period_label DESC LIMIT 1
               ) AS target_value,
               (
                 SELECT t.period_label FROM indicator_targets t
                 WHERE t.indicator_id = i.id
                 ORDER BY t.period_label DESC LIMIT 1
               ) AS target_period,
               (
                 SELECT v.actual_value FROM indicator_values v
                 WHERE v.indicator_id = i.id
                 ORDER BY v.recorded_at DESC LIMIT 1
               ) AS actual_value,
               (
                 SELECT v.period_label FROM indicator_values v
                 WHERE v.indicator_id = i.id
                 ORDER BY v.recorded_at DESC LIMIT 1
               ) AS actual_period
        FROM indicators i
        JOIN results_frameworks f ON f.id = i.framework_id
    """
    params: dict = {"org": organization_id}
    sql += " WHERE f.organization_id = :org ORDER BY i.code"
    rows = db.fetch_all(sql, params)
    items = []
    for r in rows:
        target = r.get("target_value")
        actual = r.get("actual_value")
        gap = None
        pct = None
        if target is not None and actual is not None:
            try:
                gap = float(actual) - float(target)
                pct = (float(actual) / float(target) * 100) if float(target) else None
            except (TypeError, ValueError, ZeroDivisionError):
                pass
        items.append(
            {
                **r,
                "gap": gap,
                "achievement_pct": pct,
                "verification_status": "unverified",
                "period_label": r.get("actual_period") or r.get("target_period"),
            }
        )
    return {"items": items, "count": len(items)}


def _rows_from_import(payload: ImportPayloadIn) -> list[dict]:
    if payload.format == "csv":
        if not payload.csv_text:
            raise HTTPException(status_code=400, detail="csv_text required")
        return report_ai.parse_import_csv(payload.csv_text)
    if not payload.rows:
        raise HTTPException(status_code=400, detail="rows required for json format")
    return payload.rows


@router.post("/imports/{kind}")
def admin_import(
    kind: str,
    payload: ImportPayloadIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    allowed = {"convention", "project", "framework", "ptba", "indicators"}
    if kind not in allowed:
        raise HTTPException(
            status_code=400,
            detail=f"kind must be one of {sorted(allowed)}",
        )
    rows = _rows_from_import(payload)
    org = user.organization_id
    created: list[str] = []

    if kind == "convention":
        for row in rows:
            cid = str(uuid4())
            db.execute(
                """
                INSERT INTO conventions (
                    id, organization_id, code, title, currency, status,
                    performance_pass_score, performance_max_score, notes
                ) VALUES (
                    :id, :org, :code, :title, :currency, :status, 14, 20, :notes
                )
                """,
                {
                    "id": cid,
                    "org": org,
                    "code": row.get("code") or f"IMP-{cid[:8]}",
                    "title": row.get("title") or "Convention importée",
                    "currency": row.get("currency") or "XOF",
                    "status": row.get("status") or "active",
                    "notes": row.get("notes") or "Import admin (canevas)",
                },
            )
            created.append(cid)

    elif kind == "project":
        for row in rows:
            pid = str(uuid4())
            db.execute(
                """
                INSERT INTO projects (
                    id, organization_id, convention_id, code, title, description,
                    status, sector, location_label
                ) VALUES (
                    :id, :org, :conv, :code, :title, :desc, :status, :sector, :loc
                )
                """,
                {
                    "id": pid,
                    "org": org,
                    "conv": row.get("convention_id"),
                    "code": row.get("code") or f"PRJ-{pid[:8]}",
                    "title": row.get("title") or "Projet importé",
                    "desc": row.get("description"),
                    "status": row.get("status") or "active",
                    "sector": row.get("sector"),
                    "loc": row.get("location_label"),
                },
            )
            created.append(pid)

    elif kind == "framework":
        for row in rows:
            fid = str(uuid4())
            db.execute(
                """
                INSERT INTO results_frameworks (
                    id, organization_id, project_id, convention_id, name, scope,
                    vocabulary_json
                ) VALUES (:id, :org, :proj, :conv, :name, :scope, :vocab)
                """,
                {
                    "id": fid,
                    "org": org,
                    "proj": row.get("project_id"),
                    "conv": row.get("convention_id"),
                    "name": row.get("name") or "Cadre importé",
                    "scope": row.get("scope") or "project",
                    "vocab": row.get("vocabulary_json"),
                },
            )
            created.append(fid)

    elif kind == "ptba":
        # Called by Admin ImportsPage POST /imports/ptba — extends header-only import.
        # Reads ImportPayloadIn rows (+ optional nested nodes[]); writes ptbas + ptba_nodes.
        # User: « utilise nos conventions, importe ce quon ai vraiment de realistique »
        from app.fixtures_loader import walk_ptba_nodes

        for row in rows:
            pid = str(uuid4())
            year = int(row.get("year") or 2026)
            db.execute(
                """
                INSERT INTO ptbas (
                    id, organization_id, project_id, convention_id, year, title,
                    currency, total_budget, status
                ) VALUES (
                    :id, :org, :proj, :conv, :year, :title, :currency, :budget, :status
                )
                """,
                {
                    "id": pid,
                    "org": org,
                    "proj": row.get("project_id"),
                    "conv": row.get("convention_id"),
                    "year": year,
                    "title": row.get("title") or f"PTBA {year}",
                    "currency": row.get("currency") or "XOF",
                    "budget": float(row["total_budget"])
                    if row.get("total_budget")
                    else None,
                    "status": row.get("status") or "draft",
                },
            )
            created.append(pid)
            nodes = row.get("nodes")
            if isinstance(nodes, list) and nodes:
                id_by_path: dict[tuple, str] = {}
                sort_n = 0
                for path, node in walk_ptba_nodes(nodes):
                    sort_n += 1
                    nid = str(uuid4())
                    parent_id = id_by_path.get(path[:-1])
                    id_by_path[path] = nid
                    amount = node.get("amount")
                    db.execute(
                        """
                        INSERT INTO ptba_nodes (
                            id, ptba_id, parent_id, level_key, code, title, iov, unit,
                            responsible, amount, funding_source, rf_node_id, sort_order
                        ) VALUES (
                            :id, :ptba, :parent, :level, :code, :title, :iov, :unit,
                            :resp, :amount, :funding, NULL, :sort
                        )
                        """,
                        {
                            "id": nid,
                            "ptba": pid,
                            "parent": parent_id,
                            "level": node.get("level_key") or "activity",
                            "code": node.get("code"),
                            "title": node.get("title"),
                            "iov": node.get("iov"),
                            "unit": node.get("unit"),
                            "resp": node.get("responsible"),
                            "amount": float(amount)
                            if amount not in (None, "")
                            else None,
                            "funding": node.get("funding_source"),
                            "sort": sort_n,
                        },
                    )

    elif kind == "indicators":
        for row in rows:
            fw = row.get("framework_id")
            if not fw:
                raise HTTPException(
                    status_code=400,
                    detail="framework_id required for indicators import",
                )
            iid = str(uuid4())
            db.execute(
                """
                INSERT INTO indicators (
                    id, framework_id, code, name, indicator_type, unit,
                    baseline_value, definition, data_source
                ) VALUES (
                    :id, :fw, :code, :name, :itype, :unit, :base, :defn, :src
                )
                """,
                {
                    "id": iid,
                    "fw": fw,
                    "code": row.get("code") or f"IND-{iid[:8]}",
                    "name": row.get("name") or "Indicateur importé",
                    "itype": row.get("indicator_type") or "quantitative",
                    "unit": row.get("unit"),
                    "base": float(row["baseline_value"])
                    if row.get("baseline_value") not in (None, "")
                    else None,
                    "defn": row.get("definition"),
                    "src": row.get("data_source") or "import admin",
                },
            )
            created.append(iid)

    return {
        "kind": kind,
        "imported": len(created),
        "ids": created,
        "note": (
            "Canevas JSON/CSV (forme IFRIZ/PADAAM). "
            "PTBA : champ nodes[] imbriqué OS→R→Action→Activité supporté. "
            "Pas d'import massif de dossiers organisationnels nominatifs."
        ),
    }


def _indicator_rows_for_org(organization_id: str) -> list[dict]:
    # Reuse SQL path without re-entering Depends
    class _U:
        pass

    _U.organization_id = organization_id  # type: ignore[attr-defined]
    return indicator_tracking(_U()).get("items", [])  # type: ignore[arg-type]


def _indicator_series_for_org(organization_id: str) -> list[dict]:
    return db.fetch_all(
        """
        SELECT i.code, i.name, v.period_label, v.actual_value
        FROM indicator_values v
        JOIN indicators i ON i.id = v.indicator_id
        JOIN results_frameworks f ON f.id = i.framework_id
        WHERE f.organization_id = :org
        ORDER BY i.code, v.period_label
        """,
        {"org": organization_id},
    )


def _finance_snapshot_for_org(organization_id: str) -> dict:
    row = db.fetch_one(
        """
        SELECT
          COALESCE(SUM(bl.amount_planned), 0) AS planned,
          COALESCE((
            SELECT SUM(c.amount) FROM commitments c
            JOIN budget_lines bl2 ON bl2.id = c.budget_line_id
            JOIN budget_versions bv2 ON bv2.id = bl2.budget_version_id
              AND bv2.is_current = 1
            JOIN budgets b2 ON b2.id = bv2.budget_id
            WHERE b2.organization_id = :org AND c.status != 'cancelled'
          ), 0) AS committed,
          COALESCE((
            SELECT SUM(p.amount) FROM payments p
            WHERE p.organization_id = :org AND p.status = 'paid'
          ), 0) AS paid,
          COALESCE((
            SELECT b3.currency FROM budgets b3
            WHERE b3.organization_id = :org
            ORDER BY b3.year DESC LIMIT 1
          ), 'EUR') AS currency
        FROM budget_lines bl
        JOIN budget_versions bv ON bv.id = bl.budget_version_id AND bv.is_current = 1
        JOIN budgets b ON b.id = bv.budget_id
        WHERE b.organization_id = :org
        """,
        {"org": organization_id},
    )
    return row or {"planned": 0, "committed": 0, "paid": 0, "currency": "EUR"}


@router.post("/reports/generate")
def generate_report(
    payload: ReportGenerateIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    org = user.organization_id
    activities = db.fetch_all(
        """
        SELECT id, organization_id, project_id, ptba_node_id, title, description,
               activity_date, review_status
        FROM activity_realizations
        WHERE organization_id = :org
        ORDER BY activity_date DESC
        """,
        {"org": org},
    )
    evidences = db.fetch_all(
        """
        SELECT id, activity_id, organization_id, file_name, review_status, captured_at
        FROM evidences
        WHERE organization_id = :org AND review_status = 'validated'
        ORDER BY captured_at DESC
        """,
        {"org": org},
    )
    indicator_rows = _indicator_rows_for_org(org)
    indicator_series = _indicator_series_for_org(org)
    finance = _finance_snapshot_for_org(org)
    llm_candidates = user_llm_keys.list_llm_candidates(user.user_id)
    title = payload.title or (
        f"Rapport {payload.report_type} {payload.period_label}"
    )
    meta = {
        "organization_id": org,
        "project_id": str(payload.project_id) if payload.project_id else None,
        "convention_id": str(payload.convention_id)
        if payload.convention_id
        else None,
        "report_type": payload.report_type,
        "period_label": payload.period_label,
    }

    if payload.run_ai:
        body = report_ai.enrich_report_payload(
            activities=activities,
            evidences=evidences,
            indicator_rows=indicator_rows,
            report_meta=meta,
            llm_candidates=llm_candidates,
            indicator_series=indicator_series,
            finance=finance,
        )
    else:
        body = {
            "version": 1,
            "ai_mode": "none",
            "sections": [],
            "evidence_ids": [str(e["id"]) for e in evidences],
            "indicator_snapshot": report_ai.build_indicator_snapshot(
                indicator_rows
            ),
            "charts": report_ai.build_chart_specs(
                indicator_rows=indicator_rows,
                indicator_series=indicator_series,
                finance=finance,
            ),
            "note": "Brouillon sans enrichissement IA.",
        }

    rid = str(uuid4())
    db.execute(
        """
        INSERT INTO reports (
            id, organization_id, project_id, convention_id, report_type,
            period_label, title, status, payload_json
        ) VALUES (
            :id, :org, :proj, :conv, :rtype, :period, :title, 'draft', :payload
        )
        """,
        {
            "id": rid,
            "org": org,
            "proj": str(payload.project_id) if payload.project_id else None,
            "conv": str(payload.convention_id) if payload.convention_id else None,
            "rtype": payload.report_type,
            "period": payload.period_label,
            "title": title,
            "payload": json.dumps(body, ensure_ascii=False),
        },
    )
    return {"id": rid, "title": title, "status": "draft", "payload": body}


@router.post("/reports/{report_id}/ai-enrich")
def ai_enrich_report(
    report_id: str,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    report = db.fetch_one(
        "SELECT * FROM reports WHERE id = :id", {"id": report_id}
    )
    if not report or report.get("organization_id") != user.organization_id:
        raise HTTPException(status_code=404, detail="Report not found")
    org = user.organization_id
    activities = db.fetch_all(
        """
        SELECT id, organization_id, project_id, ptba_node_id, title, description,
               activity_date, review_status
        FROM activity_realizations WHERE organization_id = :org
        """,
        {"org": org},
    )
    evidences = db.fetch_all(
        """
        SELECT id, activity_id, organization_id, file_name, review_status, captured_at
        FROM evidences
        WHERE organization_id = :org AND review_status = 'validated'
        """,
        {"org": org},
    )
    indicator_rows = _indicator_rows_for_org(org)
    indicator_series = _indicator_series_for_org(org)
    finance = _finance_snapshot_for_org(org)
    llm_candidates = user_llm_keys.list_llm_candidates(user.user_id)
    body = report_ai.enrich_report_payload(
        activities=activities,
        evidences=evidences,
        indicator_rows=indicator_rows,
        report_meta={
            "organization_id": org,
            "project_id": report.get("project_id"),
            "convention_id": report.get("convention_id"),
            "report_type": report.get("report_type"),
            "period_label": report.get("period_label"),
        },
        llm_candidates=llm_candidates,
        indicator_series=indicator_series,
        finance=finance,
    )
    db.execute(
        "UPDATE reports SET payload_json = :payload WHERE id = :id",
        {"payload": json.dumps(body, ensure_ascii=False), "id": report_id},
    )
    return {"id": report_id, "payload": body}
