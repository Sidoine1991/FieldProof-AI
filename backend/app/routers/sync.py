"""Offline-first sync for activity realizations and evidences.

Caller: main.py include_router(sync.router, prefix=/api/v1) ~L61.
Existing file (overwrite): same purpose — sync activities/evidences.
Reads/writes: activity_realizations, evidences, sync_receipts, ptba_nodes;
auth via JWT organization_id. Dates: ISO datetime from client payloads.
User: « on a installer des agent claude icic… tu peux les expoiter si les agents cursor echoe »
+ plan Agents IA perfectionnement (P0 sync auth/tenant).
"""

from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text

from app import db as app_db
from app.deps import AuthUser, get_current_user
from app.schemas import ActivitySyncIn, EvidenceSyncIn
from app.services import storage as object_storage

router = APIRouter(tags=["sync"])


@router.get("/activities")
def list_activities(
    user: Annotated[AuthUser, Depends(get_current_user)],
    limit: int = Query(50, ge=1, le=200),
) -> dict:
    query = """
        SELECT id, organization_id, project_id, ptba_node_id, title, description,
               activity_date, client_created_at, device_id, latitude, longitude,
               gps_accuracy_m, sync_status, review_status, server_received_at, version
        FROM activity_realizations
        WHERE organization_id = :org
        ORDER BY server_received_at DESC LIMIT :limit
    """
    with app_db.engine.connect() as conn:
        rows = conn.execute(
            text(query), {"org": user.organization_id, "limit": limit}
        ).mappings().all()
    return {"items": [dict(r) for r in rows], "count": len(rows)}


@router.post("/sync/activities")
def sync_activity(
    payload: ActivitySyncIn,
    user: Annotated[AuthUser, Depends(get_current_user)],
) -> dict:
    if str(payload.organization_id) != user.organization_id:
        raise HTTPException(status_code=403, detail="Organization mismatch")

    org = user.organization_id
    with app_db.engine.begin() as conn:
        prior = conn.execute(
            text("SELECT entity_id FROM sync_receipts WHERE operation_id = :op"),
            {"op": str(payload.operation_id)},
        ).first()
        if prior:
            return {
                "status": "already_processed",
                "operation_id": str(payload.operation_id),
                "activity_id": str(prior[0]),
            }

        existing = conn.execute(
            text(
                """
                SELECT id, organization_id FROM activity_realizations
                WHERE id = :id
                """
            ),
            {"id": str(payload.activity_id)},
        ).mappings().first()
        if existing:
            if str(existing["organization_id"]) != org:
                raise HTTPException(
                    status_code=409,
                    detail="Activity id belongs to another organization",
                )
            conn.execute(
                text(
                    """
                    INSERT INTO sync_receipts (operation_id, entity_type, entity_id)
                    VALUES (:op, 'activity', :id)
                    """
                ),
                {"op": str(payload.operation_id), "id": str(payload.activity_id)},
            )
            return {
                "status": "already_processed",
                "operation_id": str(payload.operation_id),
                "activity_id": str(payload.activity_id),
            }

        ptba_ok = conn.execute(
            text(
                """
                SELECT n.id FROM ptba_nodes n
                JOIN ptbas p ON p.id = n.ptba_id
                WHERE n.id = :nid AND p.organization_id = :org
                """
            ),
            {"nid": str(payload.ptba_node_id), "org": org},
        ).first()
        if not ptba_ok:
            raise HTTPException(
                status_code=400,
                detail="ptba_node_id invalide ou hors organisation",
            )

        if payload.project_id:
            proj_ok = conn.execute(
                text(
                    """
                    SELECT id FROM projects
                    WHERE id = :id AND organization_id = :org
                    """
                ),
                {"id": str(payload.project_id), "org": org},
            ).first()
            if not proj_ok:
                raise HTTPException(
                    status_code=400,
                    detail="project_id invalide ou hors organisation",
                )

        result = conn.execute(
            text(
                """
                INSERT INTO activity_realizations (
                    id, organization_id, project_id, ptba_node_id, operation_id,
                    title, description, activity_date, client_created_at, device_id,
                    latitude, longitude, gps_accuracy_m
                ) VALUES (
                    :id, :org, :project, :ptba, :op,
                    :title, :description, :date, :created, :device,
                    :lat, :lon, :acc
                )
                ON CONFLICT (id) DO NOTHING
                """
            ),
            {
                "id": str(payload.activity_id),
                "org": org,
                "project": str(payload.project_id) if payload.project_id else None,
                "ptba": str(payload.ptba_node_id),
                "op": str(payload.operation_id),
                "title": payload.title,
                "description": payload.description,
                "date": payload.activity_date,
                "created": payload.client_created_at,
                "device": payload.device_id,
                "lat": payload.latitude,
                "lon": payload.longitude,
                "acc": payload.gps_accuracy_m,
            },
        )
        if result.rowcount == 0:
            raise HTTPException(
                status_code=409,
                detail="Activity insert conflict without prior row",
            )

        conn.execute(
            text(
                """
                INSERT INTO sync_receipts (operation_id, entity_type, entity_id)
                VALUES (:op, 'activity', :id)
                """
            ),
            {"op": str(payload.operation_id), "id": str(payload.activity_id)},
        )

    return {
        "status": "synced",
        "operation_id": str(payload.operation_id),
        "activity_id": str(payload.activity_id),
        "server_received_at": datetime.now(timezone.utc).isoformat(),
        "review_status": "collected",
    }


@router.post("/sync/evidences")
def sync_evidence(
    payload: EvidenceSyncIn,
    user: Annotated[AuthUser, Depends(get_current_user)],
) -> dict:
    if str(payload.organization_id) != user.organization_id:
        raise HTTPException(status_code=403, detail="Organization mismatch")

    org = user.organization_id
    try:
        return _sync_evidence_tx(payload, org)
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001 — return JSON, avoid aborted fetch
        raise HTTPException(
            status_code=500,
            detail=f"Evidence sync failed: {exc}",
        ) from exc


def _sync_evidence_tx(payload: EvidenceSyncIn, org: str) -> dict:
    with app_db.engine.begin() as conn:
        prior = conn.execute(
            text("SELECT entity_id FROM sync_receipts WHERE operation_id = :op"),
            {"op": str(payload.operation_id)},
        ).first()
        if prior:
            return {
                "status": "already_processed",
                "operation_id": str(payload.operation_id),
                "evidence_id": str(prior[0]),
            }

        existing = conn.execute(
            text(
                """
                SELECT id, organization_id FROM evidences WHERE id = :id
                """
            ),
            {"id": str(payload.evidence_id)},
        ).mappings().first()
        if existing:
            if str(existing["organization_id"]) != org:
                raise HTTPException(
                    status_code=409,
                    detail="Evidence id belongs to another organization",
                )
            conn.execute(
                text(
                    """
                    INSERT INTO sync_receipts (operation_id, entity_type, entity_id)
                    VALUES (:op, 'evidence', :id)
                    """
                ),
                {"op": str(payload.operation_id), "id": str(payload.evidence_id)},
            )
            return {
                "status": "already_processed",
                "operation_id": str(payload.operation_id),
                "evidence_id": str(payload.evidence_id),
            }

        activity = conn.execute(
            text(
                """
                SELECT id FROM activity_realizations
                WHERE id = :id AND organization_id = :org
                """
            ),
            {"id": str(payload.activity_id), "org": org},
        ).first()
        if not activity:
            raise HTTPException(
                status_code=409,
                detail="Activity must be synchronized before its evidences",
            )

        duplicate = conn.execute(
            text(
                """
                SELECT id FROM evidences
                WHERE content_sha256 = :hash AND id <> :id
                  AND organization_id = :org
                LIMIT 1
                """
            ),
            {
                "hash": payload.content_sha256.lower(),
                "id": str(payload.evidence_id),
                "org": org,
            },
        ).first()

        storage_key = object_storage.evidence_key(org, str(payload.evidence_id))
        stored = False
        if payload.content_base64:
            try:
                saved = object_storage.save_base64(
                    organization_id=org,
                    evidence_id=str(payload.evidence_id),
                    content_base64=payload.content_base64,
                    expected_sha256=payload.content_sha256,
                )
                storage_key = saved["storage_key"]
                stored = True
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc

        review_status = "duplicate_suspect" if duplicate else "collected"

        result = conn.execute(
            text(
                """
                INSERT INTO evidences (
                    id, activity_id, organization_id, operation_id, file_name, mime_type,
                    size_bytes, content_sha256, captured_at, client_created_at,
                    device_id, latitude, longitude, gps_accuracy_m,
                    storage_key, duplicate_of, review_status
                ) VALUES (
                    :id, :activity, :org, :op, :name, :mime,
                    :size, :hash, :captured, :created,
                    :device, :lat, :lon, :acc,
                    :storage, :dup, :review
                )
                ON CONFLICT (id) DO NOTHING
                """
            ),
            {
                "id": str(payload.evidence_id),
                "activity": str(payload.activity_id),
                "org": org,
                "op": str(payload.operation_id),
                "name": payload.file_name,
                "mime": payload.mime_type,
                "size": payload.size_bytes,
                "hash": payload.content_sha256.lower(),
                "captured": payload.captured_at,
                "created": payload.client_created_at,
                "device": payload.device_id,
                "lat": payload.latitude,
                "lon": payload.longitude,
                "acc": payload.gps_accuracy_m,
                "storage": storage_key,
                "dup": str(duplicate[0]) if duplicate else None,
                "review": review_status,
            },
        )
        if result.rowcount == 0:
            raise HTTPException(
                status_code=409,
                detail="Evidence insert conflict without prior row",
            )

        conn.execute(
            text(
                """
                INSERT INTO sync_receipts (operation_id, entity_type, entity_id)
                VALUES (:op, 'evidence', :id)
                """
            ),
            {"op": str(payload.operation_id), "id": str(payload.evidence_id)},
        )

    return {
        "status": "synced",
        "operation_id": str(payload.operation_id),
        "evidence_id": str(payload.evidence_id),
        "review_status": review_status,
        "duplicate_of": str(duplicate[0]) if duplicate else None,
        "server_received_at": datetime.now(timezone.utc).isoformat(),
        "storage_key": storage_key,
        "blob_stored": stored,
        "note": (
            "Blob stored locally under storage_root."
            if stored
            else "Metadata only; send content_base64 to persist blob."
        ),
    }
