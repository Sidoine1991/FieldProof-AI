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

from app.db import execute, fetch_one, init_db
from app.security import hash_password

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

PACK_DIR = Path(__file__).resolve().parents[2] / "docs" / "demo_paix_du_monde"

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
    path = PACK_DIR / name
    if not path.exists():
        raise FileNotFoundError(f"Pack manquant: {path}")
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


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
        return

    budget_rows = [
        r for r in _read_csv("06_budget_par_pays.csv") if r.get("country_code") != "TOTAL"
    ]
    activities = _read_csv("09_jeu_donnees_activites.csv")
    evidences = _read_csv("10_preuves/inventaire_preuves.csv")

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

    for row in evidences:
        act = act_id_map.get(row["activity_id"])
        if not act:
            continue
        execute(
            """
            INSERT INTO evidences (
                id, activity_id, organization_id, operation_id, file_name,
                mime_type, size_bytes, content_sha256, captured_at,
                client_created_at, device_id, latitude, longitude, review_status
            ) VALUES (
                :id, :act, :org, :op, :fname, :mime, 96000, :hash,
                :cap, :cap, 'seed-pmsf', NULL, NULL, :status
            )
            """,
            {
                "id": _stable_uuid(f"ev:{row['evidence_id']}"),
                "act": act,
                "org": ORG_ID,
                "op": _stable_uuid(f"evop:{row['evidence_id']}"),
                "fname": row["file_name"],
                "mime": row.get("mime_type") or "image/jpeg",
                "hash": hashlib.sha256(row["file_name"].encode()).hexdigest(),
                "cap": row["captured_at"],
                "status": row.get("review_status") or "submitted",
            },
        )

    _ensure_users()
    print(
        "Seed PMSF OK — org PMSF-DEMO, convention CONV-PMSF-2026-01, "
        f"{len(activities)} activites, {len(evidences)} preuves."
    )
    print(
        "Comptes: admin.pmsf@demo.fieldproof.local / "
        "terrain.pmsf@demo.fieldproof.local (mdp: demo-pmsf-change-me)"
    )


if __name__ == "__main__":
    seed()
