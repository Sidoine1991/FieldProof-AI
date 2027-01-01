"""Results frameworks, RF nodes, indicators, targets, values.

Caller: main.py include_router(frameworks.router, prefix=/api/v1).
No prior file. Tables: results_frameworks, rf_nodes, indicators,
indicator_targets, indicator_values. Schemas: FrameworkIn, RfNodeIn,
IndicatorIn, IndicatorTargetIn, IndicatorValueIn.
User: "vas propre… architecture comple… demos".
"""

from uuid import uuid4

from fastapi import APIRouter, Query

from app import db
from app.schemas import (
    FrameworkIn,
    IndicatorIn,
    IndicatorTargetIn,
    IndicatorValueIn,
    RfNodeIn,
)

router = APIRouter(tags=["frameworks"])


@router.get("/frameworks")
def list_frameworks(organization_id: str | None = Query(None)) -> dict:
    sql = (
        "SELECT id, organization_id, project_id, convention_id, name, scope, "
        "vocabulary_json, created_at FROM results_frameworks"
    )
    params: dict = {}
    if organization_id:
        sql += " WHERE organization_id = :org"
        params["org"] = organization_id
    sql += " ORDER BY name"
    items = db.fetch_all(sql, params)
    return {"items": items, "count": len(items)}


@router.post("/frameworks", status_code=201)
def create_framework(payload: FrameworkIn) -> dict:
    fid = str(uuid4())
    db.execute(
        """
        INSERT INTO results_frameworks (
            id, organization_id, project_id, convention_id, name, scope, vocabulary_json
        ) VALUES (:id, :org, :proj, :conv, :name, :scope, :vocab)
        """,
        {
            "id": fid,
            "org": str(payload.organization_id),
            "proj": str(payload.project_id) if payload.project_id else None,
            "conv": str(payload.convention_id) if payload.convention_id else None,
            "name": payload.name,
            "scope": payload.scope,
            "vocab": payload.vocabulary_json,
        },
    )
    return {"id": fid, **payload.model_dump(mode="json")}


@router.get("/frameworks/{framework_id}/nodes")
def list_rf_nodes(framework_id: str) -> dict:
    items = db.fetch_all(
        """
        SELECT id, framework_id, parent_id, level_key, code, title, description, sort_order
        FROM rf_nodes WHERE framework_id = :fid ORDER BY sort_order, code
        """,
        {"fid": framework_id},
    )
    return {"items": items, "count": len(items)}


@router.post("/rf-nodes", status_code=201)
def create_rf_node(payload: RfNodeIn) -> dict:
    nid = str(uuid4())
    db.execute(
        """
        INSERT INTO rf_nodes (
            id, framework_id, parent_id, level_key, code, title, description, sort_order
        ) VALUES (:id, :fw, :parent, :level, :code, :title, :desc, :sort)
        """,
        {
            "id": nid,
            "fw": str(payload.framework_id),
            "parent": str(payload.parent_id) if payload.parent_id else None,
            "level": payload.level_key,
            "code": payload.code,
            "title": payload.title,
            "desc": payload.description,
            "sort": payload.sort_order,
        },
    )
    return {"id": nid, **payload.model_dump(mode="json")}


@router.get("/indicators")
def list_indicators(framework_id: str | None = Query(None)) -> dict:
    sql = (
        "SELECT id, framework_id, rf_node_id, code, name, indicator_type, unit, "
        "baseline_value, baseline_year, is_corporate, definition, data_source, "
        "max_score, created_at FROM indicators"
    )
    params: dict = {}
    if framework_id:
        sql += " WHERE framework_id = :fw"
        params["fw"] = framework_id
    sql += " ORDER BY code"
    items = db.fetch_all(sql, params)
    return {"items": items, "count": len(items)}


@router.post("/indicators", status_code=201)
def create_indicator(payload: IndicatorIn) -> dict:
    iid = str(uuid4())
    db.execute(
        """
        INSERT INTO indicators (
            id, framework_id, rf_node_id, code, name, indicator_type, unit,
            baseline_value, baseline_year, is_corporate, definition, data_source, max_score
        ) VALUES (
            :id, :fw, :node, :code, :name, :itype, :unit,
            :base, :byear, :corp, :defn, :src, :maxs
        )
        """,
        {
            "id": iid,
            "fw": str(payload.framework_id),
            "node": str(payload.rf_node_id) if payload.rf_node_id else None,
            "code": payload.code,
            "name": payload.name,
            "itype": payload.indicator_type,
            "unit": payload.unit,
            "base": payload.baseline_value,
            "byear": payload.baseline_year,
            "corp": 1 if payload.is_corporate else 0,
            "defn": payload.definition,
            "src": payload.data_source,
            "maxs": payload.max_score,
        },
    )
    return {"id": iid, **payload.model_dump(mode="json")}


@router.get("/indicator-targets")
def list_indicator_targets(indicator_id: str | None = Query(None)) -> dict:
    """Called by IndicatorsEvolutionPage (App.tsx). Reads indicator_targets."""
    sql = (
        "SELECT id, indicator_id, period_label, target_value, "
        "disaggregation_json, created_at FROM indicator_targets"
    )
    params: dict = {}
    if indicator_id:
        sql += " WHERE indicator_id = :ind"
        params["ind"] = indicator_id
    sql += " ORDER BY period_label"
    items = db.fetch_all(sql, params)
    return {"items": items, "count": len(items)}


@router.post("/indicator-targets", status_code=201)
def create_indicator_target(payload: IndicatorTargetIn) -> dict:
    tid = str(uuid4())
    db.execute(
        """
        INSERT INTO indicator_targets (
            id, indicator_id, period_label, target_value, disaggregation_json
        ) VALUES (:id, :ind, :period, :target, :disagg)
        """,
        {
            "id": tid,
            "ind": str(payload.indicator_id),
            "period": payload.period_label,
            "target": payload.target_value,
            "disagg": payload.disaggregation_json,
        },
    )
    return {"id": tid, **payload.model_dump(mode="json")}


@router.get("/indicator-values")
def list_indicator_values(indicator_id: str | None = Query(None)) -> dict:
    sql = (
        "SELECT id, indicator_id, period_label, actual_value, is_cumulative, "
        "source_kind, notes, recorded_at FROM indicator_values"
    )
    params: dict = {}
    if indicator_id:
        sql += " WHERE indicator_id = :ind"
        params["ind"] = indicator_id
    sql += " ORDER BY recorded_at DESC"
    items = db.fetch_all(sql, params)
    return {"items": items, "count": len(items)}


@router.post("/indicator-values", status_code=201)
def create_indicator_value(payload: IndicatorValueIn) -> dict:
    vid = str(uuid4())
    db.execute(
        """
        INSERT INTO indicator_values (
            id, indicator_id, period_label, actual_value, is_cumulative, source_kind, notes
        ) VALUES (:id, :ind, :period, :actual, :cum, :src, :notes)
        """,
        {
            "id": vid,
            "ind": str(payload.indicator_id),
            "period": payload.period_label,
            "actual": payload.actual_value,
            "cum": 1 if payload.is_cumulative else 0,
            "src": payload.source_kind,
            "notes": payload.notes,
        },
    )
    return {"id": vid, **payload.model_dump(mode="json")}
