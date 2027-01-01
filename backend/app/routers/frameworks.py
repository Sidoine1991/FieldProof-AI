"""Results frameworks, RF nodes, indicators, targets, values.

Caller: main.py include_router(frameworks.router, prefix=/api/v1).
No prior file. Tables: results_frameworks, rf_nodes, indicators,
indicator_targets, indicator_values. Schemas: FrameworkIn, RfNodeIn,
IndicatorIn, IndicatorTargetIn, IndicatorValueIn.
User: "vas propre… architecture comple… demos".
"""

from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query

from app import db
from app.deps import AuthUser, get_current_user, require_admin
from app.schemas import (
    FrameworkIn,
    IndicatorIn,
    IndicatorTargetIn,
    IndicatorValueIn,
    RfNodeIn,
)
from app.services.audit import record_audit

router = APIRouter(tags=["frameworks"])


def _assert_framework_in_org(framework_id: str, org_id: str) -> None:
    row = db.fetch_one(
        "SELECT id FROM results_frameworks WHERE id = :id AND organization_id = :org",
        {"id": framework_id, "org": org_id},
    )
    if not row:
        raise HTTPException(status_code=404, detail="Framework not found")


def _assert_indicator_in_org(indicator_id: str, org_id: str) -> None:
    row = db.fetch_one(
        """
        SELECT i.id FROM indicators i
        JOIN results_frameworks f ON f.id = i.framework_id
        WHERE i.id = :id AND f.organization_id = :org
        """,
        {"id": indicator_id, "org": org_id},
    )
    if not row:
        raise HTTPException(status_code=404, detail="Indicator not found")


@router.get("/frameworks")
def list_frameworks(
    user: Annotated[AuthUser, Depends(get_current_user)],
) -> dict:
    items = db.fetch_all(
        "SELECT id, organization_id, project_id, convention_id, name, scope, "
        "vocabulary_json, created_at FROM results_frameworks "
        "WHERE organization_id = :org ORDER BY name",
        {"org": user.organization_id},
    )
    return {"items": items, "count": len(items)}


@router.post("/frameworks", status_code=201)
def create_framework(
    payload: FrameworkIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    fid = str(uuid4())
    org_id = user.organization_id
    db.execute(
        """
        INSERT INTO results_frameworks (
            id, organization_id, project_id, convention_id, name, scope, vocabulary_json
        ) VALUES (:id, :org, :proj, :conv, :name, :scope, :vocab)
        """,
        {
            "id": fid,
            "org": org_id,
            "proj": str(payload.project_id) if payload.project_id else None,
            "conv": str(payload.convention_id) if payload.convention_id else None,
            "name": payload.name,
            "scope": payload.scope,
            "vocab": payload.vocabulary_json,
        },
    )
    record_audit(
        organization_id=org_id,
        user_id=user.user_id,
        action="framework.create",
        entity_type="results_framework",
        entity_id=fid,
        detail={"name": payload.name, "scope": payload.scope},
    )
    data = payload.model_dump(mode="json")
    data["organization_id"] = org_id
    return {"id": fid, **data}


@router.get("/frameworks/{framework_id}/nodes")
def list_rf_nodes(
    framework_id: str,
    user: Annotated[AuthUser, Depends(get_current_user)],
) -> dict:
    _assert_framework_in_org(framework_id, user.organization_id)
    items = db.fetch_all(
        """
        SELECT id, framework_id, parent_id, level_key, code, title, description, sort_order
        FROM rf_nodes WHERE framework_id = :fid ORDER BY sort_order, code
        """,
        {"fid": framework_id},
    )
    return {"items": items, "count": len(items)}


@router.post("/rf-nodes", status_code=201)
def create_rf_node(
    payload: RfNodeIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    _assert_framework_in_org(str(payload.framework_id), user.organization_id)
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
    record_audit(
        organization_id=user.organization_id,
        user_id=user.user_id,
        action="rf_node.create",
        entity_type="rf_node",
        entity_id=nid,
        detail={"code": payload.code, "title": payload.title},
    )
    return {"id": nid, **payload.model_dump(mode="json")}


@router.get("/indicators")
def list_indicators(
    user: Annotated[AuthUser, Depends(get_current_user)],
    framework_id: str | None = Query(None),
) -> dict:
    sql = (
        "SELECT i.id, i.framework_id, i.rf_node_id, i.code, i.name, i.indicator_type, "
        "i.unit, i.baseline_value, i.baseline_year, i.is_corporate, i.definition, "
        "i.data_source, i.max_score, i.created_at "
        "FROM indicators i "
        "JOIN results_frameworks f ON f.id = i.framework_id "
        "WHERE f.organization_id = :org"
    )
    params: dict = {"org": user.organization_id}
    if framework_id:
        sql += " AND i.framework_id = :fw"
        params["fw"] = framework_id
    sql += " ORDER BY i.code"
    items = db.fetch_all(sql, params)
    return {"items": items, "count": len(items)}


@router.post("/indicators", status_code=201)
def create_indicator(
    payload: IndicatorIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    _assert_framework_in_org(str(payload.framework_id), user.organization_id)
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
    record_audit(
        organization_id=user.organization_id,
        user_id=user.user_id,
        action="indicator.create",
        entity_type="indicator",
        entity_id=iid,
        detail={"code": payload.code, "name": payload.name},
    )
    return {"id": iid, **payload.model_dump(mode="json")}


@router.get("/indicator-targets")
def list_indicator_targets(
    user: Annotated[AuthUser, Depends(get_current_user)],
    indicator_id: str | None = Query(None),
) -> dict:
    """Called by IndicatorsEvolutionPage (App.tsx). Reads indicator_targets."""
    sql = (
        "SELECT t.id, t.indicator_id, t.period_label, t.target_value, "
        "t.disaggregation_json "
        "FROM indicator_targets t "
        "JOIN indicators i ON i.id = t.indicator_id "
        "JOIN results_frameworks f ON f.id = i.framework_id "
        "WHERE f.organization_id = :org"
    )
    params: dict = {"org": user.organization_id}
    if indicator_id:
        sql += " AND t.indicator_id = :ind"
        params["ind"] = indicator_id
    sql += " ORDER BY t.period_label"
    items = db.fetch_all(sql, params)
    return {"items": items, "count": len(items)}


@router.post("/indicator-targets", status_code=201)
def create_indicator_target(
    payload: IndicatorTargetIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    _assert_indicator_in_org(str(payload.indicator_id), user.organization_id)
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
    record_audit(
        organization_id=user.organization_id,
        user_id=user.user_id,
        action="indicator_target.create",
        entity_type="indicator_target",
        entity_id=tid,
        detail={"indicator_id": str(payload.indicator_id), "period": payload.period_label},
    )
    return {"id": tid, **payload.model_dump(mode="json")}


@router.get("/indicator-values")
def list_indicator_values(
    user: Annotated[AuthUser, Depends(get_current_user)],
    indicator_id: str | None = Query(None),
) -> dict:
    sql = (
        "SELECT v.id, v.indicator_id, v.period_label, v.actual_value, v.is_cumulative, "
        "v.source_kind, v.notes, v.recorded_at "
        "FROM indicator_values v "
        "JOIN indicators i ON i.id = v.indicator_id "
        "JOIN results_frameworks f ON f.id = i.framework_id "
        "WHERE f.organization_id = :org"
    )
    params: dict = {"org": user.organization_id}
    if indicator_id:
        sql += " AND v.indicator_id = :ind"
        params["ind"] = indicator_id
    sql += " ORDER BY v.recorded_at DESC"
    items = db.fetch_all(sql, params)
    return {"items": items, "count": len(items)}


@router.post("/indicator-values", status_code=201)
def create_indicator_value(
    payload: IndicatorValueIn,
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    _assert_indicator_in_org(str(payload.indicator_id), user.organization_id)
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
    record_audit(
        organization_id=user.organization_id,
        user_id=user.user_id,
        action="indicator_value.create",
        entity_type="indicator_value",
        entity_id=vid,
        detail={
            "indicator_id": str(payload.indicator_id),
            "period": payload.period_label,
            "actual_value": payload.actual_value,
        },
    )
    return {"id": vid, **payload.model_dump(mode="json")}
