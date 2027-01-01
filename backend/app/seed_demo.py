"""Demo seed — architecture M&E complète, forme conventions IFRIZ/PADAAM.

Caller: `python -m app.seed_demo` (CLI). Not imported by API by default.
Reads `fixtures/ifriz_padaam_2026_canevas.json` (structure PTBA réelle, agrégats).
Writes organizations, donors, conventions, projects, results_frameworks,
rf_nodes, indicators, targets/values, ptbas, ptba_nodes, reports, finance, field.
No nominative CEP lists / secrets. User: « utilise nos conventions, importe
ce quon ai vraiment de realistique ».
"""

from __future__ import annotations

import json
from uuid import uuid4

from app.db import execute, fetch_all, fetch_one, init_db
from app.fixtures_loader import load_ifriz_canevas, walk_ptba_nodes

ORG_ID = "00000000-0000-4000-8000-000000000001"
DONOR_ID = "00000000-0000-4000-8000-000000000010"
CONV_ID = "00000000-0000-4000-8000-000000000020"
PROJECT_ID = "00000000-0000-4000-8000-000000000030"
FW_ID = "00000000-0000-4000-8000-000000000040"
PTBA_ID = "00000000-0000-4000-8000-000000000050"
BUDGET_ID = "00000000-0000-4000-8000-000000000060"
BUDGET_VERSION_ID = "00000000-0000-4000-8000-000000000061"
FORM_TEMPLATE_ID = "00000000-0000-4000-8000-000000000070"
DEMO_ACTIVITY_ID = "00000000-0000-4000-8000-000000000080"
BENEFICIARY_A_ID = "00000000-0000-4000-8000-000000000081"
BENEFICIARY_B_ID = "00000000-0000-4000-8000-000000000082"
DELIVERABLE_A_ID = "00000000-0000-4000-8000-000000000090"
DELIVERABLE_B_ID = "00000000-0000-4000-8000-000000000091"
FEEDBACK_A_ID = "00000000-0000-4000-8000-000000000092"
REQ_A1_ID = "00000000-0000-4000-8000-000000000093"
REQ_A2_ID = "00000000-0000-4000-8000-000000000094"
REQ_B1_ID = "00000000-0000-4000-8000-000000000095"
# Nœud PTBA primaire (conseil agricole CEP) — finance + activité terrain
PRIMARY_PTBA_ACTIVITY_ID = "00000000-0000-4000-8000-0000000000a1"
DEMO_EVIDENCE_ID = "00000000-0000-4000-8000-0000000000a2"
# Passation de marchés (PPM) & audit initiaux démo (continuum local → international)
PROC_ID_1 = "00000000-0000-4000-8000-0000000000b1"
PROC_ID_2 = "00000000-0000-4000-8000-0000000000b2"
PROC_ID_3 = "00000000-0000-4000-8000-0000000000b3"
PROC_ID_4 = "00000000-0000-4000-8000-0000000000b4"
PROC_ID_5 = "00000000-0000-4000-8000-0000000000b5"
PROC_ID_6 = "00000000-0000-4000-8000-0000000000b6"
AUDIT_DEMO_ID_1 = "00000000-0000-4000-8000-0000000000c1"
AUDIT_DEMO_ID_2 = "00000000-0000-4000-8000-0000000000c2"
AUDIT_DEMO_ID_3 = "00000000-0000-4000-8000-0000000000c3"
AUDIT_DEMO_ID_4 = "00000000-0000-4000-8000-0000000000c4"


def _ensure_empty_or_skip() -> bool:
    existing = fetch_one(
        "SELECT id FROM organizations WHERE id = :id", {"id": ORG_ID}
    )
    return existing is None


def upgrade_to_ifriz_catalogue() -> bool:
    """Migrate legacy CONV-DEMO catalogue → forme IFRIZ/PADAAM (idempotent)."""
    org = fetch_one("SELECT id, code FROM organizations WHERE id = :id", {"id": ORG_ID})
    if not org:
        return False
    conv_row = fetch_one(
        "SELECT id, code FROM conventions WHERE id = :id", {"id": CONV_ID}
    )
    primary = fetch_one(
        "SELECT id FROM ptba_nodes WHERE id = :id", {"id": PRIMARY_PTBA_ACTIVITY_ID}
    )
    has_ifriz_ind = fetch_one(
        "SELECT id FROM indicators WHERE framework_id=:fw AND code='IND-PROD-FORMES'",
        {"fw": FW_ID},
    )
    needs = (
        (org.get("code") or "") in ("DEMO-ONG", "DEMO")
        or (conv_row and (conv_row.get("code") or "").startswith("CONV-DEMO"))
        or primary is None
        or has_ifriz_ind is None
    )
    if not needs:
        print("Catalogue déjà forme IFRIZ/PADAAM — skip upgrade.")
        return False

    cane = load_ifriz_canevas()
    conv = cane["convention"]
    proj = cane["project"]
    donor = cane["donor"]
    ptba = cane["ptba"]

    # Upgrade partiel impossible sans cadre : laisser seed() compléter le catalogue.
    if not fetch_one(
        "SELECT id FROM results_frameworks WHERE id = :id", {"id": FW_ID}
    ):
        print(
            "Upgrade IFRIZ: results_frameworks absent — "
            "seed() doit compléter le catalogue (skip upgrade)."
        )
        return False

    execute(
        "UPDATE organizations SET code=:code, name=:name, org_type=:otype WHERE id=:id",
        {
            "id": ORG_ID,
            "code": "IFRIZ-DEMO",
            "name": "IFRIZ-Bénin (démo architecture FieldProof)",
            "otype": "interprofession",
        },
    )
    execute(
        "UPDATE donors SET code=:code, name=:name WHERE id=:id",
        {"id": DONOR_ID, "code": donor["code"], "name": donor["name"]},
    )
    execute(
        """
        UPDATE conventions SET code=:code, title=:title, start_date=:start,
          end_date=:end, amount_total=:amount, notes=:notes,
          performance_pass_score=:pass, performance_max_score=:maxs
        WHERE id=:id
        """,
        {
            "id": CONV_ID,
            "code": conv["code"],
            "title": conv["title"],
            "start": conv["start_date"],
            "end": conv["end_date"],
            "amount": conv["amount_total"],
            "notes": conv.get("notes"),
            "pass": conv.get("performance_pass_score") or 14,
            "maxs": conv.get("performance_max_score") or 20,
        },
    )
    execute(
        """
        UPDATE projects SET code=:code, title=:title, description=:desc,
          sector=:sector, location_label=:loc, start_date=:start, end_date=:end
        WHERE id=:id
        """,
        {
            "id": PROJECT_ID,
            "code": proj["code"],
            "title": proj["title"],
            "desc": proj.get("description"),
            "sector": proj.get("sector"),
            "loc": proj.get("location_label"),
            "start": proj.get("start_date"),
            "end": proj.get("end_date"),
        },
    )
    execute(
        """
        UPDATE ptbas SET title=:title, total_budget=:budget, status=:status
        WHERE id=:id
        """,
        {
            "id": PTBA_ID,
            "title": ptba["title"],
            "budget": ptba.get("total_budget"),
            "status": ptba.get("status") or "approved",
        },
    )

    fw = cane["framework"]
    execute(
        "UPDATE results_frameworks SET name=:name, vocabulary_json=:vocab WHERE id=:id",
        {
            "id": FW_ID,
            "name": fw["name"],
            "vocab": json.dumps(fw.get("vocabulary") or {}, ensure_ascii=False),
        },
    )
    # Replace legacy indicators (IND-01) with canevas IFRIZ/PADAAM
    legacy_ind = fetch_one(
        "SELECT id FROM indicators WHERE framework_id=:fw AND code='IND-01'",
        {"fw": FW_ID},
    )
    if legacy_ind or not fetch_one(
        "SELECT id FROM indicators WHERE framework_id=:fw AND code='IND-PROD-FORMES'",
        {"fw": FW_ID},
    ):
        old_inds = fetch_all(
            "SELECT id FROM indicators WHERE framework_id=:fw", {"fw": FW_ID}
        )
        for row in old_inds:
            execute(
                "DELETE FROM indicator_values WHERE indicator_id=:id",
                {"id": row["id"]},
            )
            execute(
                "DELETE FROM indicator_targets WHERE indicator_id=:id",
                {"id": row["id"]},
            )
        execute("DELETE FROM indicators WHERE framework_id=:fw", {"fw": FW_ID})
        execute("DELETE FROM rf_nodes WHERE framework_id=:fw", {"fw": FW_ID})
        rf_by_code: dict[str, str] = {}
        sort_rf = 0

        def _insert_rf(node: dict, parent_id: str | None) -> None:
            nonlocal sort_rf
            sort_rf += 1
            nid = str(uuid4())
            code = str(node["code"])
            rf_by_code[code] = nid
            execute(
                """
                INSERT INTO rf_nodes (
                    id, framework_id, parent_id, level_key, code, title,
                    description, sort_order
                ) VALUES (:id, :fw, :parent, :level, :code, :title, :desc, :sort)
                """,
                {
                    "id": nid,
                    "fw": FW_ID,
                    "parent": parent_id,
                    "level": node.get("level_key") or "outcome",
                    "code": code,
                    "title": node["title"],
                    "desc": node.get("description"),
                    "sort": sort_rf,
                },
            )
            for child in node.get("children") or []:
                _insert_rf(child, nid)

        for top in fw.get("nodes") or []:
            _insert_rf(top, None)
        for ind in cane.get("indicators") or []:
            ind_id = str(uuid4())
            rf_code = ind.get("rf_node_code")
            execute(
                """
                INSERT INTO indicators (
                    id, framework_id, rf_node_id, code, name, indicator_type, unit,
                    baseline_value, baseline_year, is_corporate, definition,
                    data_source, max_score
                ) VALUES (
                    :id, :fw, :node, :code, :name, :itype, :unit,
                    :base, 2025, 0, :defn, :src, 5
                )
                """,
                {
                    "id": ind_id,
                    "fw": FW_ID,
                    "node": rf_by_code.get(str(rf_code)) if rf_code else None,
                    "code": ind["code"],
                    "name": ind["name"],
                    "itype": ind.get("indicator_type") or "quantitative",
                    "unit": ind.get("unit"),
                    "base": ind.get("baseline_value"),
                    "defn": ind.get("definition"),
                    "src": ind.get("data_source") or "Canevas IFRIZ/PADAAM",
                },
            )
            execute(
                """
                INSERT INTO indicator_targets (
                    id, indicator_id, period_label, target_value, disaggregation_json
                ) VALUES (:id, :ind, '2026', :target, NULL)
                """,
                {
                    "id": str(uuid4()),
                    "ind": ind_id,
                    "target": ind.get("target_2026"),
                },
            )
            if ind.get("actual_t1") is not None:
                execute(
                    """
                    INSERT INTO indicator_values (
                        id, indicator_id, period_label, actual_value, is_cumulative,
                        source_kind, notes
                    ) VALUES (:id, :ind, '2026-T1', :actual, 1, 'manual', :notes)
                    """,
                    {
                        "id": str(uuid4()),
                        "ind": ind_id,
                        "actual": ind["actual_t1"],
                        "notes": "Valeur agrégée canevas (démo)",
                    },
                )

    # Detach FKs then rebuild PTBA tree from canevas
    execute(
        "UPDATE activity_realizations SET ptba_node_id=NULL WHERE organization_id=:org",
        {"org": ORG_ID},
    )
    execute(
        """
        UPDATE budget_lines SET ptba_node_id=NULL
        WHERE budget_version_id IN (
          SELECT bv.id FROM budget_versions bv
          JOIN budgets b ON b.id = bv.budget_id
          WHERE b.organization_id = :org
        )
        """,
        {"org": ORG_ID},
    )
    execute("DELETE FROM ptba_nodes WHERE ptba_id = :pid", {"pid": PTBA_ID})

    id_by_path: dict[tuple[str, ...], str] = {}
    sort_ptba = 0
    for path, node in walk_ptba_nodes(ptba.get("nodes") or []):
        sort_ptba += 1
        parent_id = id_by_path.get(path[:-1])
        level = node.get("level_key") or "activity"
        is_primary = bool(node.get("demo_primary")) and level == "activity"
        nid = PRIMARY_PTBA_ACTIVITY_ID if is_primary else str(uuid4())
        id_by_path[path] = nid
        execute(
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
                "ptba": PTBA_ID,
                "parent": parent_id,
                "level": level,
                "code": node.get("code"),
                "title": node.get("title"),
                "iov": node.get("iov"),
                "unit": node.get("unit"),
                "resp": node.get("responsible"),
                "amount": node.get("amount"),
                "funding": node.get("funding_source"),
                "sort": sort_ptba,
            },
        )

    execute(
        """
        UPDATE activity_realizations SET ptba_node_id=:nid, title=:title, description=:desc
        WHERE id=:id
        """,
        {
            "id": DEMO_ACTIVITY_ID,
            "nid": PRIMARY_PTBA_ACTIVITY_ID,
            "title": "Mission suivi CEP — conseil agricole (forme PADAAM)",
            "desc": "Réalisation liée ACT-2.1.3.1 — agrégats démo.",
        },
    )
    execute(
        """
        UPDATE budget_lines SET ptba_node_id=:nid, title=:title
        WHERE budget_version_id = :vid
        """,
        {
            "nid": PRIMARY_PTBA_ACTIVITY_ID,
            "title": "Ligne — conseil agricole CEP (ACT-2.1.3.1)",
            "vid": BUDGET_VERSION_ID,
        },
    )
    # Evidence validated for citations (if missing)
    if not fetch_one(
        "SELECT id FROM evidences WHERE id = :id", {"id": DEMO_EVIDENCE_ID}
    ) and fetch_one(
        "SELECT id FROM activity_realizations WHERE id = :id",
        {"id": DEMO_ACTIVITY_ID},
    ):
        execute(
            """
            INSERT INTO evidences (
                id, activity_id, organization_id, operation_id, file_name,
                mime_type, size_bytes, content_sha256, captured_at,
                client_created_at, device_id, latitude, longitude, review_status
            ) VALUES (
                :id, :act, :org, :op, :fname, 'image/jpeg', 128000, :hash,
                '2026-02-10T09:15:00', '2026-02-10T09:15:00', 'seed-device',
                7.178, 2.083, 'validated'
            )
            """,
            {
                "id": DEMO_EVIDENCE_ID,
                "org": ORG_ID,
                "act": DEMO_ACTIVITY_ID,
                "fname": "cep_suivi_demo_validated.jpg",
                "hash": "a" * 64,
                "op": "00000000-0000-4000-8000-000000000085",
            },
        )
    print("Upgrade catalogue → IFRIZ/PADAAM OK.")
    return True


def seed() -> None:
    init_db()
    org_row = fetch_one(
        "SELECT id FROM organizations WHERE id = :id", {"id": ORG_ID}
    )
    fw_row = fetch_one(
        "SELECT id FROM results_frameworks WHERE id = :id", {"id": FW_ID}
    )
    # Org seule (ex. ensure_demo_admin) ≠ catalogue : on complète sans re-INSERT org.
    if org_row and fw_row:
        print("Demo org already present — skip catalogue seed.")
        upgrade_to_ifriz_catalogue()
        seed_finance_only()
        _seed_orgintel()
        return

    cane = load_ifriz_canevas()
    conv = cane["convention"]
    proj = cane["project"]
    donor = cane["donor"]
    fw = cane["framework"]
    ptba = cane["ptba"]

    if org_row:
        print("Org démo sans cadre résultats — complète le catalogue IFRIZ.")
        execute(
            """
            UPDATE organizations
            SET code=:code, name=:name, org_type=:otype, country_code=:cc
            WHERE id=:id
            """,
            {
                "id": ORG_ID,
                "code": "IFRIZ-DEMO",
                "name": "IFRIZ-Bénin (démo architecture FieldProof)",
                "otype": "interprofession",
                "cc": "BJ",
            },
        )
    else:
        execute(
            """
            INSERT INTO organizations (id, code, name, org_type, country_code)
            VALUES (:id, :code, :name, :otype, :cc)
            """,
            {
                "id": ORG_ID,
                "code": "IFRIZ-DEMO",
                "name": "IFRIZ-Bénin (démo architecture FieldProof)",
                "otype": "interprofession",
                "cc": "BJ",
            },
        )
    execute(
        "INSERT INTO donors (id, code, name) VALUES (:id, :code, :name)",
        {"id": DONOR_ID, "code": donor["code"], "name": donor["name"]},
    )
    execute(
        """
        INSERT INTO conventions (
            id, organization_id, donor_id, code, title, start_date, end_date,
            amount_total, currency, status, performance_pass_score,
            performance_max_score, notes
        ) VALUES (
            :id, :org, :donor, :code, :title, :start, :end,
            :amount, :currency, 'active', :pass, :maxs, :notes
        )
        """,
        {
            "id": CONV_ID,
            "org": ORG_ID,
            "donor": DONOR_ID,
            "code": conv["code"],
            "title": conv["title"],
            "start": conv["start_date"],
            "end": conv["end_date"],
            "amount": conv["amount_total"],
            "currency": conv.get("currency") or "XOF",
            "pass": conv.get("performance_pass_score") or 14,
            "maxs": conv.get("performance_max_score") or 20,
            "notes": conv.get("notes"),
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
            "code": proj["code"],
            "title": proj["title"],
            "desc": proj.get("description"),
            "start": proj.get("start_date"),
            "end": proj.get("end_date"),
            "sector": proj.get("sector"),
            "loc": proj.get("location_label"),
        },
    )

    vocab = json.dumps(fw.get("vocabulary") or {}, ensure_ascii=False)
    execute(
        """
        INSERT INTO results_frameworks (
            id, organization_id, project_id, convention_id, name, scope, vocabulary_json
        ) VALUES (:id, :org, :proj, :conv, :name, :scope, :vocab)
        """,
        {
            "id": FW_ID,
            "org": ORG_ID,
            "proj": PROJECT_ID,
            "conv": CONV_ID,
            "name": fw["name"],
            "scope": fw.get("scope") or "project",
            "vocab": vocab,
        },
    )

    rf_by_code: dict[str, str] = {}
    sort_rf = 0

    def _insert_rf(node: dict, parent_id: str | None) -> None:
        nonlocal sort_rf
        sort_rf += 1
        nid = str(uuid4())
        code = str(node["code"])
        rf_by_code[code] = nid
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
                "level": node.get("level_key") or "outcome",
                "code": code,
                "title": node["title"],
                "desc": node.get("description"),
                "sort": sort_rf,
            },
        )
        for child in node.get("children") or []:
            _insert_rf(child, nid)

    for top in fw.get("nodes") or []:
        _insert_rf(top, None)

    for ind in cane.get("indicators") or []:
        ind_id = str(uuid4())
        rf_code = ind.get("rf_node_code")
        execute(
            """
            INSERT INTO indicators (
                id, framework_id, rf_node_id, code, name, indicator_type, unit,
                baseline_value, baseline_year, is_corporate, definition, data_source, max_score
            ) VALUES (
                :id, :fw, :node, :code, :name, :itype, :unit,
                :base, 2025, 0, :defn, :src, 5
            )
            """,
            {
                "id": ind_id,
                "fw": FW_ID,
                "node": rf_by_code.get(str(rf_code)) if rf_code else None,
                "code": ind["code"],
                "name": ind["name"],
                "itype": ind.get("indicator_type") or "quantitative",
                "unit": ind.get("unit"),
                "base": ind.get("baseline_value"),
                "defn": ind.get("definition"),
                "src": ind.get("data_source") or "Canevas IFRIZ/PADAAM",
            },
        )
        execute(
            """
            INSERT INTO indicator_targets (
                id, indicator_id, period_label, target_value, disaggregation_json
            ) VALUES (:id, :ind, '2026', :target, NULL)
            """,
            {
                "id": str(uuid4()),
                "ind": ind_id,
                "target": ind.get("target_2026"),
            },
        )
        if ind.get("actual_t1") is not None:
            execute(
                """
                INSERT INTO indicator_values (
                    id, indicator_id, period_label, actual_value, is_cumulative,
                    source_kind, notes
                ) VALUES (:id, :ind, '2026-T1', :actual, 1, 'manual', :notes)
                """,
                {
                    "id": str(uuid4()),
                    "ind": ind_id,
                    "actual": ind["actual_t1"],
                    "notes": "Valeur agrégée canevas (démo)",
                },
            )

    execute(
        """
        INSERT INTO ptbas (
            id, organization_id, project_id, convention_id, year, title,
            currency, total_budget, status
        ) VALUES (
            :id, :org, :proj, :conv, :year, :title, :currency, :budget, :status
        )
        """,
        {
            "id": PTBA_ID,
            "org": ORG_ID,
            "proj": PROJECT_ID,
            "conv": CONV_ID,
            "year": ptba.get("year") or 2026,
            "title": ptba["title"],
            "currency": ptba.get("currency") or "XOF",
            "budget": ptba.get("total_budget"),
            "status": ptba.get("status") or "approved",
        },
    )

    id_by_path: dict[tuple[str, ...], str] = {}
    primary_act_id = PRIMARY_PTBA_ACTIVITY_ID
    sort_ptba = 0
    for path, node in walk_ptba_nodes(ptba.get("nodes") or []):
        sort_ptba += 1
        parent_path = path[:-1]
        parent_id = id_by_path.get(parent_path)
        level = node.get("level_key") or "activity"
        is_primary = bool(node.get("demo_primary")) and level == "activity"
        nid = PRIMARY_PTBA_ACTIVITY_ID if is_primary else str(uuid4())
        if is_primary:
            primary_act_id = nid
        id_by_path[path] = nid
        # Link activity nodes under OS2/R2.2 to matching RF output when possible
        rf_link = None
        if level == "activity":
            for code in reversed(path):
                if code in rf_by_code:
                    rf_link = rf_by_code[code]
                    break
            if "R2.2" in rf_by_code and any(p.startswith("R2") for p in path):
                rf_link = rf_by_code.get("R2.2", rf_link)
        execute(
            """
            INSERT INTO ptba_nodes (
                id, ptba_id, parent_id, level_key, code, title, iov, unit,
                responsible, amount, funding_source, rf_node_id, sort_order
            ) VALUES (
                :id, :ptba, :parent, :level, :code, :title, :iov, :unit,
                :resp, :amount, :funding, :rf, :sort
            )
            """,
            {
                "id": nid,
                "ptba": PTBA_ID,
                "parent": parent_id,
                "level": level,
                "code": node.get("code"),
                "title": node.get("title"),
                "iov": node.get("iov"),
                "unit": node.get("unit"),
                "resp": node.get("responsible"),
                "amount": node.get("amount"),
                "funding": node.get("funding_source"),
                "rf": rf_link,
                "sort": sort_ptba,
            },
        )

    execute(
        """
        INSERT INTO reports (
            id, organization_id, project_id, convention_id, report_type,
            period_label, title, status, payload_json
        ) VALUES (
            :id, :org, :proj, :conv, 'quarterly', '2026-T1',
            :title, 'draft', :payload
        )
        """,
        {
            "id": str(uuid4()),
            "org": ORG_ID,
            "proj": PROJECT_ID,
            "conv": CONV_ID,
            "title": "Rapport trimestriel IFRIZ/PADAAM T1 2026 (brouillon)",
            "payload": json.dumps(
                {
                    "note": "Brouillon — générer via Admin pour citations preuves/indicateurs",
                    "convention_code": conv["code"],
                },
                ensure_ascii=False,
            ),
        },
    )

    _seed_finance(primary_act_id)
    _seed_field(primary_act_id)
    _seed_orgintel()
    _seed_procurement_and_audit(primary_act_id)

    print("Seed IFRIZ/PADAAM (forme conventions) OK.")
    print(f"  ORG_ID={ORG_ID}")
    print(f"  PROJECT_ID={PROJECT_ID}")
    print(f"  PTBA_ID={PTBA_ID}")
    print(f"  PTBA primary activity={primary_act_id}")
    print(f"  BUDGET_ID={BUDGET_ID}")
    print(f"  FORM_TEMPLATE_ID={FORM_TEMPLATE_ID}")
    print(f"  DELIVERABLE_A_ID={DELIVERABLE_A_ID}")


def _seed_finance(activity_node_id: str | None = None) -> None:
    """Budget analytique lié aux nœuds PTBA (prévu → engagé → payé démo)."""
    existing = fetch_one(
        "SELECT id FROM budgets WHERE id = :id", {"id": BUDGET_ID}
    )
    if existing:
        print("Budget démo déjà présent — skip finance seed.")
        return
    if not fetch_one("SELECT id FROM projects WHERE id = :id", {"id": PROJECT_ID}):
        print("Projet démo absent — skip finance seed.")
        return

    if not activity_node_id:
        row = fetch_one(
            """
            SELECT id FROM ptba_nodes
            WHERE ptba_id = :pid AND level_key = 'activity'
            ORDER BY sort_order LIMIT 1
            """,
            {"pid": PTBA_ID},
        )
        activity_node_id = row["id"] if row else None

    execute(
        """
        INSERT INTO budgets (
            id, organization_id, project_id, convention_id, year, title,
            currency, status
        ) VALUES (
            :id, :org, :proj, :conv, 2026, :title, 'XOF', 'approved'
        )
        """,
        {
            "id": BUDGET_ID,
            "org": ORG_ID,
            "proj": PROJECT_ID,
            "conv": CONV_ID,
            "title": "Budget analytique démo 2026",
        },
    )
    execute(
        """
        INSERT INTO budget_versions (id, budget_id, version_label, is_current, notes)
        VALUES (:id, :bid, 'initial', 1, 'Version initiale liée PTBA')
        """,
        {"id": BUDGET_VERSION_ID, "bid": BUDGET_ID},
    )

    line_id = str(uuid4())
    execute(
        """
        INSERT INTO budget_lines (
            id, budget_version_id, ptba_node_id, code, title, nature,
            amount_planned, currency, sort_order
        ) VALUES (
            :id, :vid, :ptba, 'BL-ACT-1', :title, 'activity',
            2500000, 'XOF', 1
        )
        """,
        {
            "id": line_id,
            "vid": BUDGET_VERSION_ID,
            "ptba": activity_node_id,
            "title": "Ligne démo — sessions terrain",
        },
    )

    commit_id = str(uuid4())
    execute(
        """
        INSERT INTO commitments (
            id, organization_id, budget_line_id, title, amount, currency,
            committed_at, status, notes
        ) VALUES (
            :id, :org, :line, :title, 800000, 'XOF', '2026-02-01', 'open',
            'Engagement synthétique démo'
        )
        """,
        {
            "id": commit_id,
            "org": ORG_ID,
            "line": line_id,
            "title": "Engagement prestataire formation démo",
        },
    )

    expense_id = str(uuid4())
    execute(
        """
        INSERT INTO expenses (
            id, organization_id, budget_line_id, commitment_id, activity_id,
            title, amount, currency, expense_date, status, notes
        ) VALUES (
            :id, :org, :line, :comm, NULL, :title, 350000, 'XOF',
            '2026-02-15', 'recorded', 'Dépense partielle démo'
        )
        """,
        {
            "id": expense_id,
            "org": ORG_ID,
            "line": line_id,
            "comm": commit_id,
            "title": "Facture session 1 démo",
        },
    )
    execute(
        """
        INSERT INTO payments (
            id, organization_id, expense_id, commitment_id, amount, currency,
            paid_at, status, notes
        ) VALUES (
            :id, :org, :exp, :comm, 350000, 'XOF', '2026-02-20', 'paid',
            'Paiement démo'
        )
        """,
        {
            "id": str(uuid4()),
            "org": ORG_ID,
            "exp": expense_id,
            "comm": commit_id,
        },
    )
    print("Seed finance analytique OK.")


def seed_finance_only() -> None:
    """Complète un seed org déjà présent avec budget/lignes si absents."""
    init_db()
    _seed_finance()
    _seed_field()


def _seed_field(ptba_activity_node_id: str | None = None) -> None:
    """Bénéficiaires, présence, formulaire démo (Phase 3)."""
    existing = fetch_one(
        "SELECT id FROM beneficiaries WHERE id = :id", {"id": BENEFICIARY_A_ID}
    )
    if existing:
        print("Field démo déjà présent — skip field seed.")
        return

    if not ptba_activity_node_id:
        row = fetch_one(
            """
            SELECT id FROM ptba_nodes
            WHERE ptba_id = :pid AND level_key = 'activity'
            ORDER BY sort_order LIMIT 1
            """,
            {"pid": PTBA_ID},
        )
        ptba_activity_node_id = row["id"] if row else None

    act = fetch_one(
        "SELECT id FROM activity_realizations WHERE id = :id",
        {"id": DEMO_ACTIVITY_ID},
    )
    if not act:
        execute(
            """
            INSERT INTO activity_realizations (
                id, organization_id, project_id, ptba_node_id, operation_id,
                title, description, activity_date, client_created_at, device_id
            ) VALUES (
                :id, :org, :proj, :ptba, :op,
                :title, :desc, '2026-02-10T09:00:00', '2026-02-10T09:00:00',
                'seed-device'
            )
            """,
            {
                "id": DEMO_ACTIVITY_ID,
                "org": ORG_ID,
                "proj": PROJECT_ID,
                "ptba": ptba_activity_node_id,
                "op": "00000000-0000-4000-8000-000000000083",
                "title": "Mission suivi CEP — conseil agricole (forme PADAAM)",
                "desc": "Réalisation liée ACT-2.1.3.1 — agrégats démo, sans listes nominatives org.",
            },
        )

    if not fetch_one(
        "SELECT id FROM evidences WHERE id = :id", {"id": DEMO_EVIDENCE_ID}
    ):
        execute(
            """
            INSERT INTO evidences (
                id, activity_id, organization_id, operation_id, file_name,
                mime_type, size_bytes, content_sha256, captured_at,
                client_created_at, device_id, latitude, longitude, review_status
            ) VALUES (
                :id, :act, :org, :op, :fname, 'image/jpeg', 128000, :hash,
                '2026-02-10T09:15:00', '2026-02-10T09:15:00', 'seed-device',
                7.178, 2.083, 'validated'
            )
            """,
            {
                "id": DEMO_EVIDENCE_ID,
                "org": ORG_ID,
                "act": DEMO_ACTIVITY_ID,
                "fname": "cep_suivi_demo_validated.jpg",
                "hash": "a" * 64,
                "op": "00000000-0000-4000-8000-000000000085",
            },
        )

    for bid, code, name, sex, year in [
        (BENEFICIARY_A_ID, "BEN-001", "Awa Démo", "F", 1988),
        (BENEFICIARY_B_ID, "BEN-002", "Kofi Démo", "M", 1992),
    ]:
        execute(
            """
            INSERT INTO beneficiaries (
                id, organization_id, project_id, external_code, full_name,
                sex, birth_year, locality, status, notes
            ) VALUES (
                :id, :org, :proj, :code, :name, :sex, :by, :loc, 'active', :notes
            )
            """,
            {
                "id": bid,
                "org": ORG_ID,
                "proj": PROJECT_ID,
                "code": code,
                "name": name,
                "sex": sex,
                "by": year,
                "loc": "Pôle 4 — Collines (démo)",
                "notes": "Bénéficiaire synthétique (pas de données nominatives org)",
            },
        )
        execute(
            """
            INSERT INTO attendance (
                id, organization_id, activity_id, beneficiary_id,
                present, role_label, notes
            ) VALUES (
                :id, :org, :act, :ben, 1, 'participant', 'Présence démo'
            )
            """,
            {
                "id": str(uuid4()),
                "org": ORG_ID,
                "act": DEMO_ACTIVITY_ID,
                "ben": bid,
            },
        )

    schema = json.dumps(
        {
            "fields": [
                {"key": "participants", "type": "number", "label": "Nb participants"},
                {"key": "observation", "type": "text", "label": "Observation"},
            ]
        },
        ensure_ascii=False,
    )
    execute(
        """
        INSERT INTO form_templates (
            id, organization_id, project_id, code, title, version_label,
            schema_json, is_active
        ) VALUES (
            :id, :org, :proj, 'FORM-SESSION', :title, '1', :schema, 1
        )
        """,
        {
            "id": FORM_TEMPLATE_ID,
            "org": ORG_ID,
            "proj": PROJECT_ID,
            "title": "Fiche session terrain démo",
            "schema": schema,
        },
    )
    execute(
        """
        INSERT INTO form_submissions (
            id, organization_id, template_id, activity_id, beneficiary_id,
            operation_id, payload_json, submitted_at, device_id, sync_status
        ) VALUES (
            :id, :org, :tpl, :act, NULL, :op, :payload,
            '2026-02-10T10:00:00', 'seed-device', 'synced'
        )
        """,
        {
            "id": str(uuid4()),
            "org": ORG_ID,
            "tpl": FORM_TEMPLATE_ID,
            "act": DEMO_ACTIVITY_ID,
            "op": "00000000-0000-4000-8000-000000000084",
            "payload": json.dumps(
                {"participants": 2, "observation": "Session démo OK"},
                ensure_ascii=False,
            ),
        },
    )
    print("Seed field (bénéficiaires / présence / formulaires) OK.")


def _seed_requirements() -> None:
    """Checklist pièces pour livrables démo (idempotent)."""
    if fetch_one(
        "SELECT id FROM deliverable_requirements WHERE id = :id", {"id": REQ_A1_ID}
    ):
        print("Checklist livrables déjà présente — skip.")
        return
    if not fetch_one(
        "SELECT id FROM donor_deliverables WHERE id = :id", {"id": DELIVERABLE_A_ID}
    ):
        print("Livrables absents — skip requirements.")
        return
    rows = [
        (REQ_A1_ID, DELIVERABLE_A_ID, "evidence_validated", "Preuves validées", 1, 0),
        (REQ_A2_ID, DELIVERABLE_A_ID, "indicator_actual", "Indicateurs saisis", 1, 1),
        (REQ_B1_ID, DELIVERABLE_B_ID, "payment_recorded", "Paiements enregistrés", 1, 0),
    ]
    for rid, did, key, label, minc, sort in rows:
        execute(
            """
            INSERT INTO deliverable_requirements (
                id, organization_id, deliverable_id, requirement_key,
                label, min_count, sort_order
            ) VALUES (:id, :org, :did, :key, :label, :minc, :sort)
            """,
            {
                "id": rid,
                "org": ORG_ID,
                "did": did,
                "key": key,
                "label": label,
                "minc": minc,
                "sort": sort,
            },
        )
    print("Seed checklist livrables OK.")


def _seed_orgintel() -> None:
    """Calendrier livrables bailleur + feedback communautaire (synthétique)."""
    existing = fetch_one(
        "SELECT id FROM donor_deliverables WHERE id = :id",
        {"id": DELIVERABLE_A_ID},
    )
    if not fetch_one("SELECT id FROM organizations WHERE id = :id", {"id": ORG_ID}):
        print("Organisation démo absente — skip orgintel seed.")
        return
    if existing:
        print("Org intelligence démo déjà présent — skip livrables/feedback.")
        _seed_requirements()
        return

    execute(
        """
        INSERT INTO donor_deliverables (
            id, organization_id, convention_id, project_id, donor_label,
            title, report_type, due_date, status, notes
        ) VALUES (
            :id, :org, :conv, :proj, :donor, :title, :rtype, :due, :st, :notes
        )
        """,
        {
            "id": DELIVERABLE_A_ID,
            "org": ORG_ID,
            "conv": CONV_ID,
            "proj": PROJECT_ID,
            "donor": "PADAAM / ProCaR",
            "title": "Rapport narratif T1 2026 (convention IFRIZ)",
            "rtype": "narrative",
            "due": "2026-04-15",
            "st": "due",
            "notes": "Pièces : preuves validated + indicateurs cadre logique",
        },
    )
    execute(
        """
        INSERT INTO donor_deliverables (
            id, organization_id, convention_id, project_id, donor_label,
            title, report_type, due_date, status, notes
        ) VALUES (
            :id, :org, :conv, :proj, :donor, :title, :rtype, :due, :st, :notes
        )
        """,
        {
            "id": DELIVERABLE_B_ID,
            "org": ORG_ID,
            "conv": CONV_ID,
            "proj": PROJECT_ID,
            "donor": "PADAAM / ProCaR",
            "title": "Rapport financier semestriel S1 2026",
            "rtype": "financial",
            "due": "2026-07-31",
            "st": "planned",
            "notes": "Aligner prévu / engagé / payé (PTBA IFRIZ)",
        },
    )
    execute(
        """
        INSERT INTO community_feedback (
            id, organization_id, project_id, locality, channel, category,
            sentiment, message, status, reported_at
        ) VALUES (
            :id, :org, :proj, :loc, :ch, :cat, :sent, :msg, :st, :reported
        )
        """,
        {
            "id": FEEDBACK_A_ID,
            "org": ORG_ID,
            "proj": PROJECT_ID,
            "loc": "Commune démo Nord",
            "ch": "field",
            "cat": "access",
            "sent": "concern",
            "msg": (
                "Les horaires de session ne conviennent pas aux maraîchers "
                "(retour synthétique démo)."
            ),
            "st": "open",
            "reported": "2026-02-12T09:30:00",
        },
    )
    _seed_requirements()
    print("Seed orgintel (livrables bailleur / feedback) OK.")


def seed_orgintel_only() -> None:
    init_db()
    _seed_orgintel()


def _seed_procurement_and_audit(ptba_activity_node_id: str | None = None) -> None:
    """Seed PPM demo lines (coop → national → bailleur) + initial audit events."""
    if not fetch_one("SELECT id FROM organizations WHERE id = :id", {"id": ORG_ID}):
        print("Organisation démo absente — skip procurement seed.")
        return

    if fetch_one("SELECT id FROM procurement_items WHERE id = :id", {"id": PROC_ID_1}):
        print("PPM démo déjà présent — skip procurement seed.")
    else:
        if not ptba_activity_node_id:
            row = fetch_one(
                """
                SELECT id FROM ptba_nodes
                WHERE ptba_id = :pid AND level_key = 'activity'
                ORDER BY sort_order LIMIT 1
                """,
                {"pid": PTBA_ID},
            )
            ptba_activity_node_id = row["id"] if row else None

        items = [
            {
                "id": PROC_ID_1,
                "code": "PPM-2026-COOP-01",
                "title": "Kits de pesée, sacs hermétiques et bâches de séchage (coopératives)",
                "category": "goods",
                "method": "DC",
                "estimated_amount": 3200000,
                "awarded_amount": 2950000,
                "currency": "XOF",
                "donor_ano_required": 0,
                "donor_ano_status": "not_required",
                "status": "completed",
                "target_date": "2026-03-15",
                "published_at": "2026-02-05",
                "awarded_at": "2026-02-26",
                "contract_ref": "BC-2026-011",
                "supplier_name": "AgroMatériels Nord (démo)",
                "manual_ref": "Manuel coopérative §2.1 — 3 cotations comparées",
                "notes": "Économie de 250 000 XOF. Réception validée avec PV signé.",
            },
            {
                "id": PROC_ID_2,
                "code": "PPM-2026-COOP-02",
                "title": "Impression des carnets CEP et fiches de présence terrain",
                "category": "services",
                "method": "CF",
                "estimated_amount": 1800000,
                "awarded_amount": 1680000,
                "currency": "XOF",
                "donor_ano_required": 0,
                "donor_ano_status": "not_required",
                "status": "contracted",
                "target_date": "2026-04-10",
                "published_at": "2026-03-01",
                "awarded_at": "2026-03-25",
                "contract_ref": "CTR-2026-019",
                "supplier_name": "Imprimerie Horizon (démo)",
                "manual_ref": "Procédure nationale CF §3.4",
                "notes": "Lot unique couvrant 12 communes pilotes.",
            },
            {
                "id": PROC_ID_3,
                "code": "PPM-2026-NAT-03",
                "title": "Tablettes durcies et batteries solaires pour agents S&E",
                "category": "goods",
                "method": "AOR",
                "estimated_amount": 12500000,
                "awarded_amount": None,
                "currency": "XOF",
                "donor_ano_required": 0,
                "donor_ano_status": "not_required",
                "status": "evaluating",
                "target_date": "2026-06-30",
                "published_at": "2026-05-04",
                "awarded_at": None,
                "contract_ref": None,
                "supplier_name": None,
                "manual_ref": "Code national marchés publics — AOR",
                "notes": "4 offres techniques reçues. Commission d'évaluation en cours.",
            },
            {
                "id": PROC_ID_4,
                "code": "PPM-2026-INT-04",
                "title": "Réhabilitation de 2 magasins de stockage villageois (aires de séchage)",
                "category": "works",
                "method": "AOO",
                "estimated_amount": 48000000,
                "awarded_amount": None,
                "currency": "XOF",
                "donor_ano_required": 1,
                "donor_ano_status": "pending",
                "status": "dao_prep",
                "target_date": "2026-11-30",
                "published_at": None,
                "awarded_at": None,
                "contract_ref": None,
                "supplier_name": None,
                "manual_ref": "Directives bailleur AOO / Revue préalable ANO",
                "notes": "Projet de DAO transmis au bailleur pour Avis de Non-Objection.",
            },
            {
                "id": PROC_ID_5,
                "code": "PPM-2026-INT-05",
                "title": "Audit technique et financier indépendant à mi-parcours",
                "category": "consulting",
                "method": "DP",
                "estimated_amount": 15000000,
                "awarded_amount": 14100000,
                "currency": "XOF",
                "donor_ano_required": 1,
                "donor_ano_status": "granted",
                "status": "awarded",
                "target_date": "2027-02-28",
                "published_at": "2026-09-10",
                "awarded_at": "2026-11-18",
                "contract_ref": "CTR-CONS-2026-05",
                "supplier_name": "Cabinet Vérif&Co Afrique (démo)",
                "manual_ref": "Sélection SBQC — Directives internationales",
                "notes": "ANO bailleur reçu le 12/11/2026. Démarrage mission prévu T1 2027.",
            },
            {
                "id": PROC_ID_6,
                "code": "PPM-2026-DER-06",
                "title": "Maintenance d'urgence relais télécom zones rurales enclavées",
                "category": "services",
                "method": "GG",
                "estimated_amount": 4200000,
                "awarded_amount": None,
                "currency": "XOF",
                "donor_ano_required": 1,
                "donor_ano_status": "pending",
                "status": "planned",
                "target_date": "2027-01-25",
                "published_at": None,
                "awarded_at": None,
                "contract_ref": None,
                "supplier_name": "Opérateur unique zone Nord (démo)",
                "manual_ref": "Dérogation gré à gré §6.2 — justification écrite jointe",
                "notes": "Un seul prestataire agréé dans la zone. Demande d'ANO soumise.",
            },
        ]

        for it in items:
            execute(
                """
                INSERT INTO procurement_items (
                    id, organization_id, project_id, convention_id, ptba_node_id,
                    code, title, category, method, estimated_amount, awarded_amount,
                    currency, donor_ano_required, donor_ano_status, status,
                    target_date, published_at, awarded_at, contract_ref, supplier_name,
                    manual_ref, notes
                ) VALUES (
                    :id, :org, :proj, :conv, :ptba,
                    :code, :title, :category, :method, :estimated_amount, :awarded_amount,
                    :currency, :donor_ano_required, :donor_ano_status, :status,
                    :target_date, :published_at, :awarded_at, :contract_ref, :supplier_name,
                    :manual_ref, :notes
                )
                """,
                {
                    **it,
                    "org": ORG_ID,
                    "proj": PROJECT_ID,
                    "conv": CONV_ID,
                    "ptba": ptba_activity_node_id,
                },
            )
        print("Seed PPM (6 marchés coopérative / national / bailleur) OK.")

    if not fetch_one("SELECT id FROM audit_events WHERE id = :id", {"id": AUDIT_DEMO_ID_1}):
        audit_rows = [
            (
                AUDIT_DEMO_ID_1,
                "convention.create",
                "convention",
                CONV_ID,
                {"code": "CONV-IFRIZ-2026", "note": "Initialisation cadre de référence démo"},
            ),
            (
                AUDIT_DEMO_ID_2,
                "evidence.review",
                "evidence",
                DEMO_EVIDENCE_ID,
                {"review_status": "validated", "notes": "Preuve CEP conforme et horodatée"},
            ),
            (
                AUDIT_DEMO_ID_3,
                "procurement.create",
                "procurement_item",
                PROC_ID_4,
                {"code": "PPM-2026-INT-04", "method": "AOO", "donor_ano_required": True},
            ),
            (
                AUDIT_DEMO_ID_4,
                "procurement.update",
                "procurement_item",
                PROC_ID_5,
                {"code": "PPM-2026-INT-05", "donor_ano_status": "granted", "status": "awarded"},
            ),
        ]
        for aid, action, etype, eid, detail in audit_rows:
            execute(
                """
                INSERT INTO audit_events (
                    id, organization_id, user_id, action, entity_type, entity_id, detail_json
                ) VALUES (
                    :id, :org, NULL, :action, :etype, :eid, :detail
                )
                """,
                {
                    "id": aid,
                    "org": ORG_ID,
                    "action": action,
                    "etype": etype,
                    "eid": eid,
                    "detail": json.dumps(detail, ensure_ascii=False),
                },
            )
        print("Seed audit_events initiaux OK.")


def seed_procurement_only() -> None:
    init_db()
    _seed_procurement_and_audit()


if __name__ == "__main__":
    import sys

    seed()
    seed_finance_only()
    seed_orgintel_only()
    seed_procurement_only()
    if "--force-ifriz" in sys.argv:
        upgrade_to_ifriz_catalogue()
