"""Seed démo Paix du Monde Sans Frontières (PMSF).

Caller: `python -m app.seed_paix_du_monde`
Does not replace IFRIZ (`app.seed_demo`). Reads pack under
`docs/demo_paix_du_monde/` (budget, activités, inventaire preuves).
User: « CONINU » script seed Paix du Monde.
"""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from uuid import uuid4

import base64
import sys

from app.db import execute, fetch_all, fetch_one, init_db
from app.security import hash_password
from app.services import storage as object_storage

# IDs distincts de seed_demo (IFRIZ) pour coexistence
ORG_ID = "10000000-0000-4000-8000-000000000001"
DONOR_ID = "10000000-0000-4000-8000-000000000010"
CONV_ID = "10000000-0000-4000-8000-000000000020"
PROJECT_ID = "10000000-0000-4000-8000-000000000030"
FW_ID = "10000000-0000-4000-8000-000000000040"
PTBA_ID = "10000000-0000-4000-8000-000000000050"
BUDGET_ID = "10000000-0000-4000-8000-000000000060"
BUDGET_VERSION_ID = "10000000-0000-4000-8000-000000000061"
ADMIN_USER_ID = "10000000-0000-4000-8000-000000000070"
FIELD_USER_ID = "10000000-0000-4000-8000-000000000071"
PRIMARY_PTBA_ID = "10000000-0000-4000-8000-0000000000a1"


def pack_dir() -> Path:
    here = Path(__file__).resolve()
    for candidate in (
        here.parents[2] / "docs" / "demo_paix_du_monde",
        here.parents[1] / "docs" / "demo_paix_du_monde",
    ):
        if candidate.is_dir():
            return candidate
    raise FileNotFoundError("Pack docs/demo_paix_du_monde introuvable")


PACK_DIR = pack_dir()

# Cumulative series toward 2026 targets (see 04_cadre_logique_indicateurs.md).
INDICATOR_SERIES: dict[str, dict[str, float]] = {
    "IND-DIA-01": {"2026-T1": 70, "2026-T2": 150, "2026-T3": 230, "2026-T4": 290},
    "IND-MED-01": {"2026-T1": 40, "2026-T2": 85, "2026-T3": 130, "2026-T4": 165},
    "IND-ACC-01": {"2026-T1": 12, "2026-T2": 28, "2026-T3": 44, "2026-T4": 58},
    "IND-FOR-01": {"2026-T1": 95, "2026-T2": 210, "2026-T3": 340, "2026-T4": 450},
    "IND-PAR-01": {"2026-T1": 14, "2026-T2": 30, "2026-T3": 46, "2026-T4": 60},
    "IND-PRV-01": {"2026-T1": 180, "2026-T2": 420, "2026-T3": 680, "2026-T4": 880},
    "IND-RAP-01": {"2026-T1": 1, "2026-T2": 2, "2026-T3": 3, "2026-T4": 3},
}

INDICATORS = [
    ("IND-DIA-01", "Espaces de dialogue tenus", "nombre", 0, 320, "R1.1"),
    ("IND-MED-01", "Mediations accompagnees", "nombre", 0, 180, "R1.2"),
    ("IND-ACC-01", "Accords locaux signes ou renouveles", "nombre", 0, 64, "R1.2"),
    ("IND-FOR-01", "Mediateurs / animateurs formes", "personnes", 0, 480, "R2.1"),
    ("IND-PAR-01", "Structures partenaires actives", "structures", 0, 64, "R2.2"),
    ("IND-PRV-01", "Preuves validees S&E", "pieces", 0, 960, "R3.1"),
    ("IND-RAP-01", "Rapports trimestriels soumis a temps", "rapports", 0, 4, "R3.2"),
]

RF_TREE = [
    {
        "code": "OG",
        "level_key": "impact",
        "title": "Reduction des tensions communautaires",
        "children": [
            {
                "code": "OS1",
                "level_key": "outcome",
                "title": "Mecanismes locaux de mediation et dialogue",
                "children": [
                    {
                        "code": "R1.1",
                        "level_key": "output",
                        "title": "Espaces de dialogue actifs",
                        "children": [],
                    },
                    {
                        "code": "R1.2",
                        "level_key": "output",
                        "title": "Accords locaux formalises",
                        "children": [],
                    },
                ],
            },
            {
                "code": "OS2",
                "level_key": "outcome",
                "title": "Competences des mediateurs",
                "children": [
                    {
                        "code": "R2.1",
                        "level_key": "output",
                        "title": "Mediateurs formes",
                        "children": [],
                    },
                    {
                        "code": "R2.2",
                        "level_key": "output",
                        "title": "Structures partenaires accompagnees",
                        "children": [],
                    },
                ],
            },
            {
                "code": "OS3",
                "level_key": "outcome",
                "title": "Suivi verifiable",
                "children": [
                    {
                        "code": "R3.1",
                        "level_key": "output",
                        "title": "Preuves revues",
                        "children": [],
                    },
                    {
                        "code": "R3.2",
                        "level_key": "output",
                        "title": "Indicateurs et rapports a temps",
                        "children": [],
                    },
                ],
            },
        ],
    }
]

PTBA_NODES = [
    ("COMP-A", "component", "Dialogue et mediation", None, None),
    ("ML-A-02", "activity", "Formation mediateurs communautaires lot 1", "COMP-A", 42000),
    ("ML-A-03", "activity", "Ouverture espaces de dialogue Mali", "COMP-A", 36000),
    ("ML-A-04", "activity", "Cycle mediations Q1 Mali", "COMP-A", 48000),
    ("BF-A-02", "activity", "Formation animateurs lot 1", "COMP-A", 38000),
    ("BF-A-05", "activity", "Ateliers jeunesse clubs de paix", "COMP-A", 46000),
    ("NE-A-02", "activity", "Formation mediateurs lot 1 Niger", "COMP-A", 40000),
    ("NE-A-05", "activity", "Dialogue intercommunautaire", "COMP-A", 48000),
    ("COMP-B", "component", "Renforcement des capacites", None, None),
    ("COMP-C", "component", "Suivi evaluation et capitalisation", None, None),
    ("ML-C-01", "activity", "Collecte preuves et revue S&E Mali", "COMP-C", 42000),
    ("COMP-D", "component", "Coordination regionale", None, None),
    ("SN-D-01", "activity", "Coordination regionale Dakar", "COMP-D", 30000),
]


def _read_csv(name: str) -> list[dict[str, str]]:
    path = pack_dir() / name
    if not path.exists():
        raise FileNotFoundError(f"Pack manquant: {path}")
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def _store_evidence_file(evidence_id: str, file_name: str) -> tuple[str, int, str]:
    src = pack_dir() / "10_preuves" / file_name
    if not src.is_file():
        raise FileNotFoundError(f"Preuve pack absente: {src}")
    raw = src.read_bytes()
    saved = object_storage.save_base64(
        organization_id=ORG_ID,
        evidence_id=evidence_id,
        content_base64=base64.b64encode(raw).decode("ascii"),
    )
    return saved["storage_key"], int(saved["size_bytes"]), str(saved["content_sha256"])


def _upsert_evidences() -> int:
    activities = {
        r["activity_id"]: _stable_uuid(f"act:{r['activity_id']}")
        for r in _read_csv("09_jeu_donnees_activites.csv")
    }
    n = 0
    for row in _read_csv("10_preuves/inventaire_preuves.csv"):
        act = activities.get(row["activity_id"])
        if not act:
            continue
        eid = _stable_uuid(f"ev:{row['evidence_id']}")
        storage_key, size_bytes, digest = _store_evidence_file(eid, row["file_name"])
        existing = fetch_one("SELECT id FROM evidences WHERE id = :id", {"id": eid})
        if existing:
            execute(
                """
                UPDATE evidences SET
                  file_name=:fname, mime_type=:mime, size_bytes=:size,
                  content_sha256=:hash, storage_key=:storage,
                  review_status=:status, captured_at=:cap
                WHERE id=:id
                """,
                {
                    "id": eid,
                    "fname": row["file_name"],
                    "mime": row.get("mime_type") or "image/jpeg",
                    "size": size_bytes,
                    "hash": digest,
                    "storage": storage_key,
                    "status": row.get("review_status") or "submitted",
                    "cap": row["captured_at"],
                },
            )
        else:
            execute(
                """
                INSERT INTO evidences (
                    id, activity_id, organization_id, operation_id, file_name,
                    mime_type, size_bytes, content_sha256, captured_at,
                    client_created_at, device_id, latitude, longitude,
                    review_status, storage_key
                ) VALUES (
                    :id, :act, :org, :op, :fname, :mime, :size, :hash,
                    :cap, :cap, 'seed-pmsf', NULL, NULL, :status, :storage
                )
                """,
                {
                    "id": eid,
                    "act": act,
                    "org": ORG_ID,
                    "op": _stable_uuid(f"evop:{row['evidence_id']}"),
                    "fname": row["file_name"],
                    "mime": row.get("mime_type") or "image/jpeg",
                    "size": size_bytes,
                    "hash": digest,
                    "cap": row["captured_at"],
                    "status": row.get("review_status") or "submitted",
                    "storage": storage_key,
                },
            )
        n += 1
    return n


def _upsert_indicator_series() -> int:
    inds = fetch_all(
        "SELECT id, code FROM indicators WHERE framework_id = :fw",
        {"fw": FW_ID},
    )
    by_code = {str(r["code"]): str(r["id"]) for r in inds}
    n = 0
    for code, series in INDICATOR_SERIES.items():
        ind_id = by_code.get(code)
        if not ind_id:
            continue
        for period, actual in series.items():
            existing = fetch_one(
                """
                SELECT id FROM indicator_values
                WHERE indicator_id = :ind AND period_label = :period
                """,
                {"ind": ind_id, "period": period},
            )
            if existing:
                execute(
                    """
                    UPDATE indicator_values
                    SET actual_value=:actual, is_cumulative=1, source_kind='manual',
                        notes=:notes
                    WHERE id=:id
                    """,
                    {
                        "id": existing["id"],
                        "actual": actual,
                        "notes": "Serie demo PMSF (cumulative)",
                    },
                )
            else:
                execute(
                    """
                    INSERT INTO indicator_values (
                        id, indicator_id, period_label, actual_value, is_cumulative,
                        source_kind, notes
                    ) VALUES (
                        :id, :ind, :period, :actual, 1, 'manual', :notes
                    )
                    """,
                    {
                        "id": str(uuid4()),
                        "ind": ind_id,
                        "period": period,
                        "actual": actual,
                        "notes": "Serie demo PMSF (cumulative)",
                    },
                )
            n += 1
    return n


def _upsert_finance_execution() -> dict[str, float]:
    """Align engagé/payé with mid-year activity progress (EUR)."""
    lines = fetch_all(
        """
        SELECT bl.id, bl.code, bl.amount_planned, bl.currency
        FROM budget_lines bl
        JOIN budget_versions bv ON bv.id = bl.budget_version_id AND bv.is_current = 1
        JOIN budgets b ON b.id = bv.budget_id
        WHERE b.organization_id = :org
        ORDER BY bl.sort_order
        """,
        {"org": ORG_ID},
    )
    # Mid-year demo: most completed activities → ~62% engagé, ~48% payé.
    commit_ratio = 0.62
    paid_ratio = 0.48
    total_c = 0.0
    total_p = 0.0
    for line in lines:
        line_id = str(line["id"])
        planned = float(line.get("amount_planned") or 0)
        if planned <= 0:
            continue
        currency = str(line.get("currency") or "EUR")
        committed = round(planned * commit_ratio, 2)
        paid = round(planned * paid_ratio, 2)
        total_c += committed
        total_p += paid
        commit_id = _stable_uuid(f"commit:{line['code']}")
        expense_id = _stable_uuid(f"exp:{line['code']}")
        payment_id = _stable_uuid(f"pay:{line['code']}")
        if fetch_one("SELECT id FROM commitments WHERE id = :id", {"id": commit_id}):
            execute(
                """
                UPDATE commitments SET amount=:amount, currency=:cur, status='open',
                  title=:title, notes=:notes
                WHERE id=:id
                """,
                {
                    "id": commit_id,
                    "amount": committed,
                    "cur": currency,
                    "title": f"Engagement execution {line['code']}",
                    "notes": "Demo PMSF — progres activites realisees 2026",
                },
            )
        else:
            execute(
                """
                INSERT INTO commitments (
                    id, organization_id, budget_line_id, title, amount, currency,
                    committed_at, status, notes
                ) VALUES (
                    :id, :org, :line, :title, :amount, :cur, '2026-03-15', 'open', :notes
                )
                """,
                {
                    "id": commit_id,
                    "org": ORG_ID,
                    "line": line_id,
                    "title": f"Engagement execution {line['code']}",
                    "amount": committed,
                    "cur": currency,
                    "notes": "Demo PMSF — progres activites realisees 2026",
                },
            )
        if fetch_one("SELECT id FROM expenses WHERE id = :id", {"id": expense_id}):
            execute(
                """
                UPDATE expenses SET amount=:amount, currency=:cur, status='recorded',
                  title=:title, notes=:notes, commitment_id=:comm
                WHERE id=:id
                """,
                {
                    "id": expense_id,
                    "amount": paid,
                    "cur": currency,
                    "title": f"Depenses terrain {line['code']}",
                    "notes": "Factures / per diem / ateliers (agrege demo)",
                    "comm": commit_id,
                },
            )
        else:
            execute(
                """
                INSERT INTO expenses (
                    id, organization_id, budget_line_id, commitment_id, activity_id,
                    title, amount, currency, expense_date, status, notes
                ) VALUES (
                    :id, :org, :line, :comm, NULL, :title, :amount, :cur,
                    '2026-06-30', 'recorded', :notes
                )
                """,
                {
                    "id": expense_id,
                    "org": ORG_ID,
                    "line": line_id,
                    "comm": commit_id,
                    "title": f"Depenses terrain {line['code']}",
                    "amount": paid,
                    "cur": currency,
                    "notes": "Factures / per diem / ateliers (agrege demo)",
                },
            )
        if fetch_one("SELECT id FROM payments WHERE id = :id", {"id": payment_id}):
            execute(
                """
                UPDATE payments SET amount=:amount, currency=:cur, status='paid',
                  notes=:notes, expense_id=:exp, commitment_id=:comm
                WHERE id=:id
                """,
                {
                    "id": payment_id,
                    "amount": paid,
                    "cur": currency,
                    "notes": "Paiements effectues au 30/06/2026 (demo)",
                    "exp": expense_id,
                    "comm": commit_id,
                },
            )
        else:
            execute(
                """
                INSERT INTO payments (
                    id, organization_id, expense_id, commitment_id, amount, currency,
                    paid_at, status, notes
                ) VALUES (
                    :id, :org, :exp, :comm, :amount, :cur, '2026-07-05', 'paid', :notes
                )
                """,
                {
                    "id": payment_id,
                    "org": ORG_ID,
                    "exp": expense_id,
                    "comm": commit_id,
                    "amount": paid,
                    "cur": currency,
                    "notes": "Paiements effectues au 30/06/2026 (demo)",
                },
            )
    return {"committed": total_c, "paid": total_p}


def refresh_pack() -> None:
    """Idempotent: preuves + series + finance execution + users."""
    init_db()
    if not fetch_one("SELECT id FROM organizations WHERE id = :id", {"id": ORG_ID}):
        print("PMSF org absente — lancez seed() d'abord.")
        return
    ev_n = _upsert_evidences()
    ind_n = _upsert_indicator_series()
    fin = _upsert_finance_execution()
    _ensure_users()
    print(
        f"Refresh PMSF OK — {ev_n} preuves, {ind_n} valeurs indicateurs, "
        f"finance engagé={fin['committed']:.0f} payé={fin['paid']:.0f} EUR."
    )


def _stable_uuid(key: str) -> str:
    digest = hashlib.sha1(f"pmsf:{key}".encode()).hexdigest()
    return f"{digest[:8]}-{digest[8:12]}-4{digest[13:16]}-8{digest[16:19]}-{digest[19:31]}"


def _insert_rf(node: dict, parent_id: str | None, rf_by_code: dict[str, str], sort: list[int]) -> None:
    sort[0] += 1
    nid = str(uuid4())
    rf_by_code[node["code"]] = nid
    execute(
        """
        INSERT INTO rf_nodes (
            id, framework_id, parent_id, level_key, code, title, description, sort_order
        ) VALUES (:id, :fw, :parent, :level, :code, :title, :desc, :sort)
        """,
        {
            "id": nid,
            "fw": FW_ID,
            "parent": parent_id,
            "level": node["level_key"],
            "code": node["code"],
            "title": node["title"],
            "desc": None,
            "sort": sort[0],
        },
    )
    for child in node.get("children") or []:
        _insert_rf(child, nid, rf_by_code, sort)


def _ensure_users() -> None:
    pwd = hash_password("demo-pmsf-change-me")
    for uid, email, name, roles in [
        (
            ADMIN_USER_ID,
            "admin.pmsf@demo.fieldproof.local",
            "Admin PMSF Demo",
            ["org_admin", "se_coord", "finance", "director"],
        ),
        (
            FIELD_USER_ID,
            "terrain.pmsf@demo.fieldproof.local",
            "Terrain PMSF Demo",
            ["field_agent"],
        ),
    ]:
        if fetch_one("SELECT id FROM users WHERE id = :id", {"id": uid}):
            continue
        existing = fetch_one("SELECT id FROM users WHERE email = :e", {"e": email})
        if existing:
            uid = existing["id"]
        else:
            execute(
                """
                INSERT INTO users (
                    id, email, full_name, password_hash, is_active, email_verified_at
                ) VALUES (:id, :email, :name, :ph, 1, CURRENT_TIMESTAMP)
                """,
                {"id": uid, "email": email, "name": name, "ph": pwd},
            )
        if not fetch_one(
            """
            SELECT id FROM memberships
            WHERE user_id = :uid AND organization_id = :org
            """,
            {"uid": uid, "org": ORG_ID},
        ):
            execute(
                """
                INSERT INTO memberships (id, user_id, organization_id, roles_json, is_active)
                VALUES (:id, :uid, :org, :roles, 1)
                """,
                {
                    "id": str(uuid4()),
                    "uid": uid,
                    "org": ORG_ID,
                    "roles": json.dumps(roles),
                },
            )

    # Also attach classic demo admin to PMSF so Chrome sessions see the pack.
    demo = fetch_one(
        "SELECT id FROM users WHERE email = :e",
        {"e": "admin@demo.fieldproof.local"},
    )
    if demo and not fetch_one(
        """
        SELECT id FROM memberships
        WHERE user_id = :uid AND organization_id = :org
        """,
        {"uid": demo["id"], "org": ORG_ID},
    ):
        execute(
            """
            INSERT INTO memberships (id, user_id, organization_id, roles_json, is_active)
            VALUES (:id, :uid, :org, :roles, 1)
            """,
            {
                "id": str(uuid4()),
                "uid": demo["id"],
                "org": ORG_ID,
                "roles": json.dumps(
                    ["org_admin", "se_coord", "finance", "director"]
                ),
            },
        )


def seed() -> None:
    init_db()
    if fetch_one("SELECT id FROM organizations WHERE id = :id", {"id": ORG_ID}):
        print("PMSF org already present — skip catalogue seed.")
        refresh_pack()
        return

    budget_rows = [
        r for r in _read_csv("06_budget_par_pays.csv") if r.get("country_code") != "TOTAL"
    ]
    activities = _read_csv("09_jeu_donnees_activites.csv")

    execute(
        """
        INSERT INTO organizations (id, code, name, org_type, country_code)
        VALUES (:id, :code, :name, :otype, :cc)
        """,
        {
            "id": ORG_ID,
            "code": "PMSF-DEMO",
            "name": "Paix du Monde Sans Frontieres (demo)",
            "otype": "ngo",
            "cc": "SN",
        },
    )
    execute(
        "INSERT INTO donors (id, code, name) VALUES (:id, :code, :name)",
        {
            "id": DONOR_ID,
            "code": "FECS-DEMO",
            "name": "Fonds Europeen pour la Cohesion et la Stabilite (fiction)",
        },
    )
    execute(
        """
        INSERT INTO conventions (
            id, organization_id, donor_id, code, title, start_date, end_date,
            amount_total, currency, status, performance_pass_score,
            performance_max_score, notes
        ) VALUES (
            :id, :org, :donor, :code, :title, :start, :end,
            :amount, 'EUR', 'active', 14, 20, :notes
        )
        """,
        {
            "id": CONV_ID,
            "org": ORG_ID,
            "donor": DONOR_ID,
            "code": "CONV-PMSF-2026-01",
            "title": "Convention FECS — programme cohesion sociale PMSF 2026",
            "start": "2026-01-01",
            "end": "2026-12-31",
            "amount": 4180000,
            "notes": "Convention fictive pack demo_paix_du_monde",
        },
    )
    execute(
        """
        INSERT INTO projects (
            id, organization_id, convention_id, code, title, description,
            start_date, end_date, status, sector, location_label
        ) VALUES (
            :id, :org, :conv, :code, :title, :desc,
            :start, :end, 'active', :sector, :loc
        )
        """,
        {
            "id": PROJECT_ID,
            "org": ORG_ID,
            "conv": CONV_ID,
            "code": "PMSF-PRCS-2026",
            "title": "Programme regional de cohesion sociale et de mediation communautaire",
            "desc": "Programme multi-pays 12 mois — fiction FieldProof PMSF.",
            "start": "2026-01-01",
            "end": "2026-12-31",
            "sector": "cohesion sociale / mediation",
            "loc": "Afrique de l'Ouest, Sahel, Libye, Iran, Afghanistan",
        },
    )

    execute(
        """
        INSERT INTO results_frameworks (
            id, organization_id, project_id, convention_id, name, scope, vocabulary_json
        ) VALUES (:id, :org, :proj, :conv, :name, 'project', :vocab)
        """,
        {
            "id": FW_ID,
            "org": ORG_ID,
            "proj": PROJECT_ID,
            "conv": CONV_ID,
            "name": "Cadre logique PMSF-PRCS-2026",
            "vocab": json.dumps(
                {"impact": "OG", "outcome": "OS", "output": "R"},
                ensure_ascii=False,
            ),
        },
    )

    rf_by_code: dict[str, str] = {}
    sort_rf = [0]
    for top in RF_TREE:
        _insert_rf(top, None, rf_by_code, sort_rf)

    for code, name, unit, baseline, target, rf_code in INDICATORS:
        ind_id = _stable_uuid(f"ind:{code}")
        execute(
            """
            INSERT INTO indicators (
                id, framework_id, rf_node_id, code, name, indicator_type, unit,
                baseline_value, baseline_year, is_corporate, definition, data_source, max_score
            ) VALUES (
                :id, :fw, :node, :code, :name, 'quantitative', :unit,
                :base, 2025, 0, :defn, :src, 5
            )
            """,
            {
                "id": ind_id,
                "fw": FW_ID,
                "node": rf_by_code.get(rf_code),
                "code": code,
                "name": name,
                "unit": unit,
                "base": baseline,
                "defn": name,
                "src": "Pack demo_paix_du_monde",
            },
        )
        execute(
            """
            INSERT INTO indicator_targets (
                id, indicator_id, period_label, target_value, disaggregation_json
            ) VALUES (:id, :ind, '2026', :target, NULL)
            """,
            {"id": str(uuid4()), "ind": ind_id, "target": target},
        )

    execute(
        """
        INSERT INTO ptbas (
            id, organization_id, project_id, convention_id, year, title,
            currency, total_budget, status
        ) VALUES (
            :id, :org, :proj, :conv, 2026, :title, 'EUR', :budget, 'approved'
        )
        """,
        {
            "id": PTBA_ID,
            "org": ORG_ID,
            "proj": PROJECT_ID,
            "conv": CONV_ID,
            "title": "PTBA PMSF-PRCS-2026",
            "budget": 4180000,
        },
    )

    id_by_code: dict[str, str] = {}
    for sort, (code, level, title, parent_code, amount) in enumerate(PTBA_NODES, start=1):
        nid = PRIMARY_PTBA_ID if code == "ML-A-02" else _stable_uuid(f"ptba:{code}")
        id_by_code[code] = nid
        execute(
            """
            INSERT INTO ptba_nodes (
                id, ptba_id, parent_id, level_key, code, title, iov, unit,
                responsible, amount, funding_source, rf_node_id, sort_order
            ) VALUES (
                :id, :ptba, :parent, :level, :code, :title, NULL, NULL,
                NULL, :amount, 'FECS', NULL, :sort
            )
            """,
            {
                "id": nid,
                "ptba": PTBA_ID,
                "parent": id_by_code.get(parent_code) if parent_code else None,
                "level": level,
                "code": code,
                "title": title,
                "amount": amount,
                "sort": sort,
            },
        )

    execute(
        """
        INSERT INTO budgets (
            id, organization_id, project_id, convention_id, year, title,
            currency, status
        ) VALUES (
            :id, :org, :proj, :conv, 2026, :title, 'EUR', 'approved'
        )
        """,
        {
            "id": BUDGET_ID,
            "org": ORG_ID,
            "proj": PROJECT_ID,
            "conv": CONV_ID,
            "title": "Budget analytique PMSF 2026 par pays",
        },
    )
    execute(
        """
        INSERT INTO budget_versions (id, budget_id, version_label, is_current, notes)
        VALUES (:id, :bid, 'initial', 1, 'Repartition 16 pays pack demo')
        """,
        {"id": BUDGET_VERSION_ID, "bid": BUDGET_ID},
    )

    for i, row in enumerate(budget_rows, start=1):
        execute(
            """
            INSERT INTO budget_lines (
                id, budget_version_id, ptba_node_id, code, title, nature,
                amount_planned, currency, sort_order
            ) VALUES (
                :id, :vid, :ptba, :code, :title, 'country',
                :amount, 'EUR', :sort
            )
            """,
            {
                "id": _stable_uuid(f"bl:{row['country_code']}"),
                "vid": BUDGET_VERSION_ID,
                "ptba": PRIMARY_PTBA_ID if row["country_code"] == "ML" else None,
                "code": f"BL-{row['country_code']}",
                "title": f"{row['country_name']} — {row.get('notes') or 'enveloppe pays'}",
                "amount": float(row["amount_eur"]),
                "sort": i,
            },
        )

    act_id_map: dict[str, str] = {}
    for row in activities:
        aid = _stable_uuid(f"act:{row['activity_id']}")
        act_id_map[row["activity_id"]] = aid
        ptba_node = id_by_code.get(row.get("ptba_code") or "") or PRIMARY_PTBA_ID
        date_raw = row["activity_date"]
        stamp = f"{date_raw}T09:00:00"
        execute(
            """
            INSERT INTO activity_realizations (
                id, organization_id, project_id, ptba_node_id, operation_id,
                title, description, activity_date, client_created_at, device_id
            ) VALUES (
                :id, :org, :proj, :ptba, :op,
                :title, :desc, :adate, :cdate, 'seed-pmsf'
            )
            """,
            {
                "id": aid,
                "org": ORG_ID,
                "proj": PROJECT_ID,
                "ptba": ptba_node,
                "op": _stable_uuid(f"op:{row['activity_id']}"),
                "title": row["title"],
                "desc": (
                    f"{row['country_code']} | {row['location']} | "
                    f"participants={row['participants']} | status={row['status']}"
                ),
                "adate": stamp,
                "cdate": stamp,
            },
        )

    ev_n = _upsert_evidences()
    ind_n = _upsert_indicator_series()
    fin = _upsert_finance_execution()
    _ensure_users()
    print(
        "Seed PMSF OK — org PMSF-DEMO, convention CONV-PMSF-2026-01, "
        f"{len(activities)} activites, {ev_n} preuves, {ind_n} valeurs indicateurs, "
        f"engagé={fin['committed']:.0f} payé={fin['paid']:.0f} EUR."
    )
    print(
        "Comptes: admin.pmsf@demo.fieldproof.local / "
        "terrain.pmsf@demo.fieldproof.local (mdp: demo-pmsf-change-me)"
    )


if __name__ == "__main__":
    if "--refresh-pmsf" in sys.argv:
        refresh_pack()
    else:
        seed()
