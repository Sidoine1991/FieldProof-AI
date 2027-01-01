"""Governance, security posture, RBAC matrix, and immutable audit trail API.

Gives organizations, auditors, and international donors verifiable visibility
over data integrity (SHA-256), access isolation, privacy posture, and every
recorded action in the organization.
"""

from __future__ import annotations

import csv
import io
import json
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse

from app import db
from app.config import settings
from app.deps import AuthUser, require_admin
from app.services.audit import record_audit

router = APIRouter(
    prefix="/governance",
    tags=["governance"],
    dependencies=[Depends(require_admin)],
)

RBAC_MATRIX = [
    {
        "resource": "Utilisateurs & rôles",
        "org_admin": "CRU",
        "director": "R",
        "se_coord": "—",
        "project_lead": "—",
        "finance": "—",
        "field_agent": "—",
        "donor_readonly": "—",
    },
    {
        "resource": "Conventions, projets & PTBA",
        "org_admin": "CRU",
        "director": "R",
        "se_coord": "RU",
        "project_lead": "RU",
        "finance": "R",
        "field_agent": "R*",
        "donor_readonly": "R*",
    },
    {
        "resource": "Indicateurs & cibles",
        "org_admin": "CRU",
        "director": "R",
        "se_coord": "CRUV",
        "project_lead": "RU",
        "finance": "R",
        "field_agent": "R",
        "donor_readonly": "R*",
    },
    {
        "resource": "Activités terrain",
        "org_admin": "R",
        "director": "R",
        "se_coord": "RU",
        "project_lead": "RU",
        "finance": "R",
        "field_agent": "CRU*",
        "donor_readonly": "—",
    },
    {
        "resource": "Preuves & revue qualité",
        "org_admin": "R",
        "director": "R",
        "se_coord": "V",
        "project_lead": "R",
        "finance": "R",
        "field_agent": "C",
        "donor_readonly": "—",
    },
    {
        "resource": "Budgets, dépenses & paiements",
        "org_admin": "R",
        "director": "R",
        "se_coord": "R",
        "project_lead": "R",
        "finance": "CRUV",
        "field_agent": "—",
        "donor_readonly": "R*",
    },
    {
        "resource": "Passation de marchés (PPM & ANO)",
        "org_admin": "CRU",
        "director": "RV",
        "se_coord": "R",
        "project_lead": "RU",
        "finance": "CRUV",
        "field_agent": "—",
        "donor_readonly": "R*",
    },
    {
        "resource": "Rapports & livrables bailleurs",
        "org_admin": "R",
        "director": "V",
        "se_coord": "CRUV",
        "project_lead": "RU",
        "finance": "R$",
        "field_agent": "—",
        "donor_readonly": "R publiés",
    },
    {
        "resource": "Journal d'audit & sécurité",
        "org_admin": "R + Export",
        "director": "R",
        "se_coord": "R",
        "project_lead": "—",
        "finance": "R",
        "field_agent": "—",
        "donor_readonly": "R sur mandat",
    },
]


@router.get("/rbac-matrix")
def get_rbac_matrix() -> dict:
    return {
        "legend": {
            "C": "Créer",
            "R": "Lire",
            "U": "Modifier",
            "V": "Valider / Approuver",
            "*": "Périmètre assigné ou publié uniquement",
            "$": "Sections financières uniquement",
        },
        "items": RBAC_MATRIX,
    }


@router.get("/audit-log")
def list_audit_log(
    user: Annotated[AuthUser, Depends(require_admin)],
    action: str | None = Query(None),
    entity_type: str | None = Query(None),
    q: str | None = Query(None),
    limit: int = Query(100, ge=1, le=500),
) -> dict:
    sql = (
        "SELECT a.id, a.organization_id, a.user_id, a.action, a.entity_type, "
        "a.entity_id, a.detail_json, a.created_at, "
        "u.email AS user_email, u.full_name AS user_name "
        "FROM audit_events a "
        "LEFT JOIN users u ON u.id = a.user_id "
        "WHERE a.organization_id = :org"
    )
    params: dict = {"org": user.organization_id, "limit": limit}
    if action:
        sql += " AND a.action = :action"
        params["action"] = action
    if entity_type:
        sql += " AND a.entity_type = :etype"
        params["etype"] = entity_type
    if q and q.strip():
        sql += (
            " AND (LOWER(a.action) LIKE :q "
            "OR LOWER(COALESCE(a.entity_type, '')) LIKE :q "
            "OR LOWER(COALESCE(a.detail_json, '')) LIKE :q "
            "OR LOWER(COALESCE(u.email, '')) LIKE :q "
            "OR LOWER(COALESCE(u.full_name, '')) LIKE :q)"
        )
        params["q"] = f"%{q.strip().lower()}%"
    sql += " ORDER BY a.created_at DESC LIMIT :limit"

    rows = db.fetch_all(sql, params)
    items = []
    for r in rows:
        raw_detail = r.get("detail_json") or "{}"
        try:
            detail = json.loads(raw_detail)
        except Exception:
            detail = {"raw": raw_detail}
        items.append(
            {
                "id": r["id"],
                "created_at": r.get("created_at"),
                "action": r.get("action"),
                "entity_type": r.get("entity_type"),
                "entity_id": r.get("entity_id"),
                "user_email": r.get("user_email") or "système",
                "user_name": r.get("user_name") or "Système",
                "detail": detail,
            }
        )

    action_rows = db.fetch_all(
        "SELECT DISTINCT action FROM audit_events "
        "WHERE organization_id = :org ORDER BY action",
        {"org": user.organization_id},
    )
    return {
        "items": items,
        "count": len(items),
        "available_actions": [str(r["action"]) for r in action_rows],
    }


@router.get("/audit-log/export")
def export_audit_log_csv(
    user: Annotated[AuthUser, Depends(require_admin)],
) -> StreamingResponse:
    rows = db.fetch_all(
        """
        SELECT a.created_at, u.full_name AS user_name, u.email AS user_email,
               a.action, a.entity_type, a.entity_id, a.detail_json
        FROM audit_events a
        LEFT JOIN users u ON u.id = a.user_id
        WHERE a.organization_id = :org
        ORDER BY a.created_at DESC
        LIMIT 2000
        """,
        {"org": user.organization_id},
    )
    record_audit(
        organization_id=user.organization_id,
        user_id=user.user_id,
        action="audit.export_csv",
        entity_type="audit_log",
        detail={"rows": len(rows)},
    )
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";")
    writer.writerow(
        [
            "Horodatage",
            "Utilisateur",
            "Email",
            "Action",
            "Type d'entité",
            "ID entité",
            "Détails JSON",
        ]
    )
    for r in rows:
        writer.writerow(
            [
                r.get("created_at") or "",
                r.get("user_name") or "Système",
                r.get("user_email") or "système",
                r.get("action") or "",
                r.get("entity_type") or "",
                r.get("entity_id") or "",
                r.get("detail_json") or "{}",
            ]
        )
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue().encode("utf-8-sig")]),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": 'attachment; filename="fieldproof_audit_log.csv"'
        },
    )


@router.get("/security-posture")
def get_security_posture(
    user: Annotated[AuthUser, Depends(require_admin)],
) -> dict:
    org_id = user.organization_id

    ev_stats = db.fetch_one(
        """
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN content_sha256 IS NOT NULL AND LENGTH(content_sha256) = 64 THEN 1 ELSE 0 END) AS hashed,
            SUM(CASE WHEN review_status = 'validated' THEN 1 ELSE 0 END) AS validated,
            SUM(CASE WHEN duplicate_of IS NOT NULL OR review_status = 'duplicate_suspect' THEN 1 ELSE 0 END) AS duplicates
        FROM evidences WHERE organization_id = :org
        """,
        {"org": org_id},
    ) or {}
    user_stats = db.fetch_one(
        """
        SELECT
            COUNT(DISTINCT u.id) AS total_users,
            SUM(CASE WHEN u.email_verified_at IS NOT NULL THEN 1 ELSE 0 END) AS verified_users
        FROM memberships m
        JOIN users u ON u.id = m.user_id
        WHERE m.organization_id = :org AND m.is_active = 1
        """,
        {"org": org_id},
    ) or {}
    audit_row = db.fetch_one(
        "SELECT COUNT(*) AS cnt FROM audit_events WHERE organization_id = :org",
        {"org": org_id},
    ) or {}
    llm_row = db.fetch_one(
        """
        SELECT COUNT(*) AS cnt FROM user_llm_keys k
        JOIN memberships m ON m.user_id = k.user_id
        WHERE m.organization_id = :org AND k.is_active = 1
        """,
        {"org": org_id},
    ) or {}
    proc_row = db.fetch_one(
        """
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN donor_ano_required = 1 AND donor_ano_status = 'pending' THEN 1 ELSE 0 END) AS ano_pending
        FROM procurement_items WHERE organization_id = :org
        """,
        {"org": org_id},
    ) or {}

    total_ev = int(ev_stats.get("total") or 0)
    hashed_ev = int(ev_stats.get("hashed") or 0)
    hash_pct = round((hashed_ev / total_ev) * 100, 1) if total_ev else 100.0
    env = (settings.app_env or "dev").lower()

    controls = [
        {
            "key": "jwt_hardening",
            "title": "Authentification JWT durcie (iss / aud / exp)",
            "status": "ok",
            "detail": f"Tokens signés ({settings.jwt_algorithm}), durée {settings.jwt_expire_minutes} min, vérification stricte émetteur/audience.",
        },
        {
            "key": "tenant_isolation",
            "title": "Isolation multi-tenant stricte",
            "status": "ok",
            "detail": "Toutes les API métier (catalogue, cadre logique, PTBA, budget, marchés, rapports, audit) filtrent sur organization_id du JWT.",
        },
        {
            "key": "security_headers",
            "title": "En-têtes HTTP OWASP & rate-limit login",
            "status": "ok",
            "detail": f"X-Content-Type-Options, X-Frame-Options DENY, Referrer-Policy, Permissions-Policy, rate-limit {settings.login_rate_limit_per_min}/min.",
        },
        {
            "key": "evidence_integrity",
            "title": "Intégrité cryptographique des preuves (SHA-256)",
            "status": "ok" if hash_pct == 100.0 else "warn",
            "detail": f"{hashed_ev}/{total_ev} preuves avec empreinte SHA-256 ({hash_pct}%).",
        },
        {
            "key": "human_review",
            "title": "Validation humaine obligatoire (IA assistive)",
            "status": "ok",
            "detail": "Aucune preuve ni synthèse IA n'est validée automatiquement. Posture alignée Principes IA de l'OCDE (2024).",
        },
        {
            "key": "byok_encryption",
            "title": "Clés LLM BYOK chiffrées au repos",
            "status": "ok",
            "detail": f"Chiffrement applicatif symétrique avant stockage ({int(llm_row.get('cnt') or 0)} clé(s) active(s) dans l'organisation).",
        },
        {
            "key": "prod_guardrails",
            "title": "Garde-fous d'environnement",
            "status": "ok" if env == "prod" else "info",
            "detail": (
                "Mode production actif : OpenAPI désactivée, HSTS forcé, comptes démo bloqués."
                if env == "prod"
                else f"Mode actif : {env}. Les garde-fous de production (HSTS, docs off, secrets forts) s'activent avec APP_ENV=prod."
            ),
        },
    ]

    return {
        "environment": env,
        "app_version": settings.app_version,
        "metrics": {
            "evidences_total": total_ev,
            "evidences_hashed": hashed_ev,
            "evidences_validated": int(ev_stats.get("validated") or 0),
            "evidences_duplicates": int(ev_stats.get("duplicates") or 0),
            "hash_coverage_pct": hash_pct,
            "users_total": int(user_stats.get("total_users") or 0),
            "users_verified": int(user_stats.get("verified_users") or 0),
            "audit_events_count": int(audit_row.get("cnt") or 0),
            "procurement_total": int(proc_row.get("total") or 0),
            "procurement_ano_pending": int(proc_row.get("ano_pending") or 0),
        },
        "controls": controls,
        "privacy_commitments": [
            {
                "title": "Minimisation des données personnelles",
                "text": "Seules les données strictement nécessaires au suivi des bénéficiaires et activités sont collectées (pas de données biométriques ni sensibles non justifiées).",
            },
            {
                "title": "Traçabilité complète des accès & décisions",
                "text": "Chaque création, revue de preuve, transition de rapport, export CSV ou opération de marché génère une entrée horodatée et attribuée.",
            },
            {
                "title": "Souveraineté & absence de revente",
                "text": "Cloisonnement strict par organisation (coopérative, ONG, ministère, bailleur) ; aucune donnée n'est partagée ni utilisée pour réentraîner des modèles tiers.",
            },
            {
                "title": "Droit d'export & réversibilité",
                "text": "Exportation CSV immédiate du journal d'audit et du plan de passation de marchés pour les comités d'audit, partenaires et bailleurs.",
            },
        ],
    }
