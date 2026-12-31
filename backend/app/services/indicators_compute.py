"""Auto-compute indicator actuals from activities / attendance.

Caller: routers/fielddata.py POST /indicators/compute.
No prior compute service. Reads activity_realizations, attendance,
indicators; writes indicator_values (source_kind=computed).
User: « OK CONINU » Phase 3.
"""

from __future__ import annotations

from uuid import uuid4

from app import db


def compute_indicators(
    organization_id: str,
    period_label: str,
    project_id: str | None = None,
    framework_id: str | None = None,
) -> dict:
    """Derive actuals: distinct beneficiaries present; activity count fallback."""
    params: dict = {"org": organization_id}
    ind_sql = """
        SELECT i.id, i.code, i.name, i.unit, i.framework_id
        FROM indicators i
        JOIN results_frameworks f ON f.id = i.framework_id
        WHERE f.organization_id = :org
    """
    if framework_id:
        ind_sql += " AND i.framework_id = :fw"
        params["fw"] = framework_id
    if project_id:
        ind_sql += " AND (f.project_id IS NULL OR f.project_id = :proj)"
        params["proj"] = project_id

    indicators = db.fetch_all(ind_sql, params)
    if not indicators:
        return {"updated": [], "count": 0, "period_label": period_label}

    att_params: dict = {"org": organization_id}
    att_sql = """
        SELECT COUNT(DISTINCT a.beneficiary_id) AS n
        FROM attendance a
        JOIN activity_realizations ar ON ar.id = a.activity_id
        WHERE a.organization_id = :org AND a.present = 1
    """
    if project_id:
        att_sql += " AND ar.project_id = :proj"
        att_params["proj"] = project_id
    att_row = db.fetch_one(att_sql, att_params) or {"n": 0}
    beneficiaries_reached = float(att_row["n"] or 0)

    act_params: dict = {"org": organization_id}
    act_sql = """
        SELECT COUNT(*) AS n FROM activity_realizations
        WHERE organization_id = :org
    """
    if project_id:
        act_sql += " AND project_id = :proj"
        act_params["proj"] = project_id
    act_row = db.fetch_one(act_sql, act_params) or {"n": 0}
    activities_count = float(act_row["n"] or 0)

    updated: list[dict] = []
    for ind in indicators:
        unit = (ind.get("unit") or "").lower()
        code = (ind.get("code") or "").upper()
        if beneficiaries_reached > 0 and (
            "person" in unit
            or "personne" in unit
            or "prod" in code.lower()
            or "benef" in code.lower()
        ):
            actual = beneficiaries_reached
            method = "attendance_distinct_beneficiaries"
        else:
            actual = activities_count if activities_count else beneficiaries_reached
            method = (
                "activity_count"
                if activities_count
                else "attendance_distinct_beneficiaries"
            )

        existing = db.fetch_one(
            """
            SELECT id FROM indicator_values
            WHERE indicator_id = :ind AND period_label = :period
              AND source_kind = 'computed'
            ORDER BY recorded_at DESC LIMIT 1
            """,
            {"ind": ind["id"], "period": period_label},
        )
        notes = f"Auto {method} · période {period_label}"
        if existing:
            db.execute(
                """
                UPDATE indicator_values
                SET actual_value = :actual, notes = :notes,
                    recorded_at = CURRENT_TIMESTAMP
                WHERE id = :id
                """,
                {"id": existing["id"], "actual": actual, "notes": notes},
            )
            vid = existing["id"]
        else:
            vid = str(uuid4())
            db.execute(
                """
                INSERT INTO indicator_values (
                    id, indicator_id, period_label, actual_value,
                    is_cumulative, source_kind, notes
                ) VALUES (
                    :id, :ind, :period, :actual, 1, 'computed', :notes
                )
                """,
                {
                    "id": vid,
                    "ind": ind["id"],
                    "period": period_label,
                    "actual": actual,
                    "notes": notes,
                },
            )
        updated.append(
            {
                "indicator_id": ind["id"],
                "code": ind["code"],
                "value_id": vid,
                "actual_value": actual,
                "method": method,
            }
        )

    return {
        "period_label": period_label,
        "updated": updated,
        "count": len(updated),
        "inputs": {
            "beneficiaries_reached": beneficiaries_reached,
            "activities_count": activities_count,
        },
    }
