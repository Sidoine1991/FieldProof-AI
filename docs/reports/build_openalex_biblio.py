"""
FieldProof AI — Corpus bibliométrique OpenAlex
Méthode type Yevide et al. (IJB 2024): multi-requêtes, dédup, filtrage, Excel + figures.
Exécution: .\\.venv\\Scripts\\python.exe build_openalex_biblio.py
"""
from __future__ import annotations

import json
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import requests
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "biblio_openalex"
FIG_DIR = OUT_DIR / "figures"
RAW_DIR = OUT_DIR / "raw"
OUT_DIR.mkdir(parents=True, exist_ok=True)
FIG_DIR.mkdir(parents=True, exist_ok=True)
RAW_DIR.mkdir(parents=True, exist_ok=True)

MAILTO = "fieldproof.ai.biblio@gmail.com"
BASE = "https://api.openalex.org/works"
HEADERS = {"User-Agent": f"FieldProofAI-Biblio/1.1 (mailto:{MAILTO})"}

# Requetes resserrees pour limiter le bruit et le rate-limit OpenAlex
QUERIES = [
    {
        "id": "Q1_mdc_me",
        "label": "Mobile data collection & M&E",
        "search": '"mobile data collection" AND ("monitoring and evaluation" OR humanitarian OR NGO)',
    },
    {
        "id": "Q2_odk_kobo",
        "label": "ODK / KoboToolbox / SurveyCTO",
        "search": '"Open Data Kit" OR KoboToolbox OR "KoBo Toolbox" OR SurveyCTO OR "ODK Collect"',
    },
    {
        "id": "Q3_geotag_verify",
        "label": "Geotagging & project verification",
        "search": 'geotagging AND (monitoring OR verification OR infrastructure) AND (project OR development OR World Bank)',
    },
    {
        "id": "Q4_rmmv",
        "label": "Remote monitoring verification aid",
        "search": '"remote monitoring" AND verification AND (humanitarian OR "development aid" OR fragile)',
    },
    {
        "id": "Q5_merl_tech",
        "label": "MERL Tech / digital M&E",
        "search": '"MERL Tech" OR "digital monitoring and evaluation" OR "ICT for monitoring and evaluation"',
    },
    {
        "id": "Q6_dhis2_digital",
        "label": "DHIS2 data quality Africa",
        "search": 'DHIS2 AND ("data quality" OR concordance OR verification) AND Africa',
    },
    {
        "id": "Q7_evidence_photo",
        "label": "Photo GPS evidence aid projects",
        "search": '(geotagged OR "GPS photo" OR "geo-tagged photo") AND (verification OR monitoring) AND (aid OR NGO OR donor OR project)',
    },
    {
        "id": "Q8_offline_field",
        "label": "Offline field data collection",
        "search": 'offline AND "data collection" AND (ODK OR Kobo OR mobile) AND (health OR humanitarian OR agriculture)',
    },
]

YEAR_MIN = 2000
YEAR_MAX = 2026
PER_PAGE = 100
MAX_PAGES_PER_QUERY = 2  # 200 docs max / requete pour stabilite API


def fetch_query(q: dict) -> list[dict]:
    results = []
    cursor = "*"
    pages = 0
    while pages < MAX_PAGES_PER_QUERY:
        params = {
            "search": q["search"],
            "filter": f"publication_year:{YEAR_MIN}-{YEAR_MAX},type:article|review",
            "per-page": PER_PAGE,
            "cursor": cursor,
            "mailto": MAILTO,
        }
        try:
            r = requests.get(BASE, params=params, headers=HEADERS, timeout=90)
            if r.status_code in (429, 401, 403):
                print(f"  {q['id']}: HTTP {r.status_code} — pause 8s puis nouvel essai")
                time.sleep(8)
                r = requests.get(BASE, params=params, headers=HEADERS, timeout=90)
            r.raise_for_status()
            data = r.json()
        except Exception as e:
            print(f"  {q['id']}: arret pagination ({e}); conservation de {len(results)} docs")
            break
        batch = data.get("results", [])
        meta = data.get("meta", {})
        for w in batch:
            w["_query_id"] = q["id"]
            w["_query_label"] = q["label"]
            results.append(w)
        pages += 1
        print(f"  {q['id']}: page {pages}, +{len(batch)} (query total {len(results)}, api≈{meta.get('count')})")
        cursor = meta.get("next_cursor")
        if not cursor or not batch:
            break
        time.sleep(1.5)
    (RAW_DIR / f"{q['id']}.json").write_text(json.dumps(results, ensure_ascii=False), encoding="utf-8")
    time.sleep(2.0)  # politesse entre requetes
    return results


def invert_abstract(inv: dict) -> str:
    positions = []
    for word, idxs in inv.items():
        for i in idxs:
            positions.append((i, word))
    positions.sort()
    return " ".join(w for _, w in positions)


def normalize_work(w: dict) -> dict | None:
    wid = w.get("id") or ""
    openalex_id = wid.split("/")[-1] if wid else None
    if not openalex_id:
        return None
    doi = (w.get("doi") or "").replace("https://doi.org/", "").lower().strip() or None
    title = (w.get("display_name") or w.get("title") or "").strip()
    if not title:
        return None
    year = w.get("publication_year")
    if year and (year < YEAR_MIN or year > YEAR_MAX):
        return None
    wtype = (w.get("type") or "").lower()

    authorships = w.get("authorships") or []
    authors, countries, institutions = [], [], []
    for a in authorships:
        an = (a.get("author") or {}).get("display_name")
        if an:
            authors.append(an)
        for inst in a.get("institutions") or []:
            if inst.get("display_name"):
                institutions.append(inst["display_name"])
            cc = inst.get("country_code")
            if cc:
                countries.append(cc)

    concepts = [c.get("display_name") for c in (w.get("concepts") or [])[:12] if c.get("display_name")]
    source = ((w.get("primary_location") or {}).get("source") or {})
    source_name = source.get("display_name") or ""
    host = ((w.get("primary_location") or {}).get("landing_page_url")) or ""
    oa = (w.get("open_access") or {}).get("is_oa")
    cited = w.get("cited_by_count") or 0
    lang = w.get("language") or ""
    abstract_inv = w.get("abstract_inverted_index") or {}
    abstract = invert_abstract(abstract_inv) if abstract_inv else ""

    blob = " ".join([title, abstract, " ".join(concepts)]).lower()
    kw_map = {
        "odk": ["open data kit", " odk ", "odk collect"],
        "kobo": ["kobotoolbox", "kobo toolbox", "kobocollect"],
        "geotag": ["geotag", "geo-tag", "geotagged"],
        "offline": ["offline", "intermittent"],
        "verification": ["verif", "integrity", "fraud", "ghost"],
        "m&e": ["monitoring and evaluation", "m&e", "merl"],
        "gps": [" gps", "geospatial", "georeferenc"],
        "photo": ["photo", "image evidence", "multimedia"],
        "africa": ["africa", "kenya", "malawi", "benin", "nigeria", "uganda", "ghana", "ethiopia"],
        "ngo": ["ngo", "humanitarian", "donor", "aid project"],
    }
    keywords_hit = []
    for k, variants in kw_map.items():
        if any(v in blob for v in variants):
            keywords_hit.append(k)

    return {
        "openalex_id": openalex_id,
        "doi": doi,
        "title": title,
        "publication_year": year,
        "type": wtype,
        "language": lang,
        "cited_by_count": cited,
        "is_oa": bool(oa),
        "source": source_name,
        "landing_page": host,
        "authors": "; ".join(authors[:20]),
        "author_count": len(authors),
        "countries": "; ".join(sorted(set(countries))),
        "country_count": len(set(countries)),
        "institutions": "; ".join(list(dict.fromkeys(institutions))[:8]),
        "concepts": "; ".join(concepts[:10]),
        "abstract": abstract[:2000],
        "keywords_hit": "; ".join(keywords_hit),
        "n_keywords_hit": len(keywords_hit),
        "query_ids": w.get("_query_id", ""),
        "query_labels": w.get("_query_label", ""),
    }


def dedupe(records: list[dict]) -> tuple[list[dict], dict]:
    by_doi, by_id, order = {}, {}, []
    stats = {"raw": len(records), "dup_doi": 0, "dup_id": 0, "kept": 0}
    for rec in records:
        qid, qlab = rec["query_ids"], rec["query_labels"]
        key_doi, key_id = rec["doi"], rec["openalex_id"]
        existing = None
        if key_doi and key_doi in by_doi:
            existing = by_doi[key_doi]
            stats["dup_doi"] += 1
        elif key_id in by_id:
            existing = by_id[key_id]
            stats["dup_id"] += 1
        if existing:
            qs = set(filter(None, existing["query_ids"].split("|") + [qid]))
            ls = set(filter(None, existing["query_labels"].split("|") + [qlab]))
            existing["query_ids"] = "|".join(sorted(qs))
            existing["query_labels"] = "|".join(sorted(ls))
            existing["cited_by_count"] = max(existing["cited_by_count"], rec["cited_by_count"])
            if rec["n_keywords_hit"] > existing["n_keywords_hit"]:
                existing["keywords_hit"] = rec["keywords_hit"]
                existing["n_keywords_hit"] = rec["n_keywords_hit"]
            continue
        by_id[key_id] = rec
        if key_doi:
            by_doi[key_doi] = rec
        order.append(rec)
    stats["kept"] = len(order)
    return order, stats


def relevance_filter(records: list[dict], min_hits: int = 1):
    kept, excluded = [], []
    for r in records:
        (kept if r["n_keywords_hit"] >= min_hits else excluded).append(r)
    return kept, excluded


def style_header(ws, row=1):
    fill = PatternFill("solid", fgColor="173D35")
    font = Font(name="Arial", bold=True, color="FFFFFF", size=10)
    for cell in ws[row]:
        cell.fill = fill
        cell.font = font
        cell.alignment = Alignment(wrap_text=True, vertical="center")


def autosize(ws, max_width=48):
    for col in ws.columns:
        letter = get_column_letter(col[0].column)
        length = max((len(str(c.value or "")) for c in col[:80]), default=8)
        ws.column_dimensions[letter].width = min(max(10, length + 2), max_width)


def write_excel(core, excluded, stats, query_stats):
    wb = Workbook()
    ws = wb.active
    ws.title = "0_Methodologie"
    meta_rows = [
        ("Titre", "Base bibliométrique FieldProof AI — suivi terrain / preuves / M&E digital"),
        ("Date extraction", datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")),
        ("Source principale", "OpenAlex API (https://api.openalex.org)"),
        ("Période", f"{YEAR_MIN}-{YEAR_MAX}"),
        ("Types inclus", "article, review"),
        ("Nb requetes", len(QUERIES)),
        ("Documents bruts (somme requetes)", stats["raw"]),
        ("Apres deduplication OpenAlex/DOI", stats["kept_dedup"]),
        ("Corpus final (pertinence >=1 mot-cle)", stats["kept_final"]),
        ("Exclus (faible pertinence)", stats["excluded"]),
        ("Doublons DOI", stats["dup_doi"]),
        ("Doublons ID OpenAlex", stats["dup_id"]),
        ("Regle dedup", "Fusion query_ids; max(cited_by_count); priorite premier enregistrement"),
        ("Filtre pertinence", "odk,kobo,geotag,offline,verification,m&e,gps,photo,africa,ngo"),
        ("Reference methodo", "Yevide et al. (2024) IJB 25(6):31-50"),
        ("Limites", "OpenAlex seul; pas de retrait manuel predatoire; anglais dominant"),
    ]
    ws.append(["Champ", "Valeur"])
    for r in meta_rows:
        ws.append(list(r))
    style_header(ws)
    autosize(ws, 80)

    wq = wb.create_sheet("1_Requetes")
    wq.append(["query_id", "label", "search_string", "n_raw_fetched"])
    for qs in query_stats:
        wq.append([qs["id"], qs["label"], qs["search"], qs["n"]])
    style_header(wq)
    autosize(wq, 60)

    cols = [
        "openalex_id", "doi", "title", "publication_year", "type", "language",
        "cited_by_count", "is_oa", "source", "authors", "author_count",
        "countries", "country_count", "institutions", "concepts",
        "keywords_hit", "n_keywords_hit", "query_ids", "query_labels",
        "landing_page", "abstract",
    ]

    def write_records(name, rows):
        w = wb.create_sheet(name)
        w.append(cols)
        for rec in rows:
            w.append([rec.get(c, "") for c in cols])
        style_header(w)
        autosize(w, 40)
        w.auto_filter.ref = w.dimensions
        w.freeze_panes = "A2"

    write_records("2_Corpus_final", core)
    write_records("3_Exclus_faible_pert", excluded)

    wa = wb.create_sheet("4_Annuel")
    wa.append(["year", "n_publications", "sum_citations", "mean_citations"])
    by_year = defaultdict(list)
    for r in core:
        if r["publication_year"]:
            by_year[r["publication_year"]].append(r["cited_by_count"])
    for y in sorted(by_year):
        cites = by_year[y]
        wa.append([y, len(cites), sum(cites), round(sum(cites) / len(cites), 2)])
    last = wa.max_row
    wa.append(["TOTAL", f"=SUM(B2:B{last})", f"=SUM(C2:C{last})", f"=IF(B{last+1}=0,0,C{last+1}/B{last+1})"])
    style_header(wa)
    autosize(wa)

    wsources = wb.create_sheet("5_Sources")
    wsources.append(["source", "n_publications", "sum_citations", "mean_citations"])
    src = defaultdict(list)
    for r in core:
        src[r["source"] or "(unknown)"].append(r["cited_by_count"])
    for s, cites in sorted(src.items(), key=lambda x: (-len(x[1]), -sum(x[1])))[:50]:
        wsources.append([s, len(cites), sum(cites), round(sum(cites) / len(cites), 2)])
    style_header(wsources)
    autosize(wsources, 50)

    wc = wb.create_sheet("6_Pays")
    wc.append(["country_code", "n_authorship_mentions", "n_papers_with_country"])
    c_mention, c_papers = Counter(), Counter()
    for r in core:
        codes = [x for x in (r["countries"] or "").split("; ") if x]
        for c in codes:
            c_mention[c] += 1
        for c in set(codes):
            c_papers[c] += 1
    for c, n in c_papers.most_common(40):
        wc.append([c, c_mention[c], n])
    style_header(wc)
    autosize(wc)

    wk = wb.create_sheet("7_Mots_cles_domaine")
    wk.append(["keyword", "n_papers"])
    kwc = Counter()
    for r in core:
        for k in (r["keywords_hit"] or "").split("; "):
            if k:
                kwc[k] += 1
    for k, n in kwc.most_common():
        wk.append([k, n])
    style_header(wk)
    autosize(wk)

    wt = wb.create_sheet("8_Top_cites")
    wt.append(cols)
    for rec in sorted(core, key=lambda x: -x["cited_by_count"])[:30]:
        wt.append([rec.get(c, "") for c in cols])
    style_header(wt)
    autosize(wt, 40)

    path = OUT_DIR / "FieldProof_AI_Base_Bibliometrique_OpenAlex.xlsx"
    wb.save(path)
    print("Excel:", path)
    return path


def make_figures(core):
    if not core:
        print("Corpus vide — figures non generees")
        return []
    plt.rcParams.update({"font.family": "DejaVu Sans", "axes.titlesize": 12, "axes.labelsize": 10, "figure.dpi": 140})
    colors = {"green": "#173D35", "leaf": "#2F6B55", "accent": "#4A90A4", "warn": "#C47B2B"}

    by_year = defaultdict(lambda: [0, 0])
    for r in core:
        y = r["publication_year"]
        if not y:
            continue
        by_year[y][0] += 1
        by_year[y][1] += r["cited_by_count"]
    years = sorted(by_year) or [YEAR_MIN]
    pubs = [by_year[y][0] for y in years]
    cites = [by_year[y][1] for y in years]

    fig, ax1 = plt.subplots(figsize=(10, 4.8))
    ax1.bar(years, pubs, color=colors["leaf"], alpha=0.85, label="Publications")
    ax1.set_xlabel("Annee de publication")
    ax1.set_ylabel("Nombre de publications", color=colors["leaf"])
    ax2 = ax1.twinx()
    ax2.plot(years, cites, color=colors["warn"], marker="o", linewidth=2)
    ax2.set_ylabel("Somme des citations", color=colors["warn"])
    ax1.set_title("Fig. 1 - Evolution temporelle des publications et citations (OpenAlex)")
    ax1.grid(axis="y", linestyle=":", alpha=0.4)
    fig.tight_layout()
    p1 = FIG_DIR / "fig1_evolution_temporelle.png"
    fig.savefig(p1, bbox_inches="tight")
    plt.close(fig)

    src = Counter((r["source"] or "(unknown)") for r in core)
    top = src.most_common(12)
    labels = [t[0][:42] + ("..." if len(t[0]) > 42 else "") for t in top][::-1]
    vals = [t[1] for t in top][::-1]
    fig, ax = plt.subplots(figsize=(10, 5.5))
    ax.barh(labels, vals, color=colors["green"])
    ax.set_xlabel("Nombre de publications")
    ax.set_title("Fig. 2 - Sources les plus productives (Top 12)")
    ax.grid(axis="x", linestyle=":", alpha=0.4)
    fig.tight_layout()
    p2 = FIG_DIR / "fig2_sources.png"
    fig.savefig(p2, bbox_inches="tight")
    plt.close(fig)

    c_papers = Counter()
    for r in core:
        for c in set(x for x in (r["countries"] or "").split("; ") if x):
            c_papers[c] += 1
    topc = c_papers.most_common(15)
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar([c for c, _ in topc], [n for _, n in topc], color=colors["accent"])
    ax.set_ylabel("Documents (au moins 1 affiliation)")
    ax.set_title("Fig. 3 - Distribution geographique (codes pays OpenAlex, Top 15)")
    ax.tick_params(axis="x", rotation=45)
    ax.grid(axis="y", linestyle=":", alpha=0.4)
    fig.tight_layout()
    p3 = FIG_DIR / "fig3_pays.png"
    fig.savefig(p3, bbox_inches="tight")
    plt.close(fig)

    kwc = Counter()
    for r in core:
        for k in (r["keywords_hit"] or "").split("; "):
            if k:
                kwc[k] += 1
    items = kwc.most_common()
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.bar([k for k, _ in items], [n for _, n in items], color=colors["leaf"])
    ax.set_ylabel("Documents")
    ax.set_title("Fig. 4 - Couverture des mots-cles domaine FieldProof")
    ax.tick_params(axis="x", rotation=30)
    ax.grid(axis="y", linestyle=":", alpha=0.4)
    fig.tight_layout()
    p4 = FIG_DIR / "fig4_mots_cles.png"
    fig.savefig(p4, bbox_inches="tight")
    plt.close(fig)

    cite_vals = [r["cited_by_count"] for r in core]
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.hist(cite_vals, bins=30, color=colors["green"], edgecolor="white")
    ax.set_xlabel("Citations (cited_by_count OpenAlex)")
    ax.set_ylabel("Nombre de documents")
    ax.set_title("Fig. 5 - Distribution des citations du corpus")
    ax.grid(axis="y", linestyle=":", alpha=0.4)
    fig.tight_layout()
    p5 = FIG_DIR / "fig5_citations.png"
    fig.savefig(p5, bbox_inches="tight")
    plt.close(fig)

    oa_yes = sum(1 for r in core if r["is_oa"])
    oa_no = len(core) - oa_yes
    fig, ax = plt.subplots(figsize=(6, 6))
    if oa_yes + oa_no == 0:
        ax.text(0.5, 0.5, "Donnees indisponibles", ha="center", va="center")
        ax.axis("off")
    else:
        ax.pie(
            [max(oa_yes, 0.001), max(oa_no, 0.001)],
            labels=["Open Access", "Non OA / inconnu"],
            autopct="%1.1f%%",
            colors=[colors["leaf"], "#C5D5CC"],
            startangle=90,
        )
    ax.set_title("Fig. 6 - Part d'acces ouvert (OpenAlex)")
    fig.tight_layout()
    p6 = FIG_DIR / "fig6_open_access.png"
    fig.savefig(p6, bbox_inches="tight")
    plt.close(fig)

    paths = [p1, p2, p3, p4, p5, p6]
    print("Figures:")
    for p in paths:
        print(" ", p)
    return paths


def main():
    all_raw = []
    query_stats = []
    print("=== Collecte OpenAlex ===")
    for q in QUERIES:
        batch = fetch_query(q)
        query_stats.append({"id": q["id"], "label": q["label"], "search": q["search"], "n": len(batch)})
        all_raw.extend(batch)

    print("Normalisation...")
    normalized = [rec for w in all_raw if (rec := normalize_work(w))]
    core_dedup, dstats = dedupe(normalized)
    final, excluded = relevance_filter(core_dedup, min_hits=1)
    stats = {
        **dstats,
        "kept_dedup": len(core_dedup),
        "kept_final": len(final),
        "excluded": len(excluded),
    }
    print("Stats:", stats)

    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "stats": stats,
        "queries": query_stats,
        "year_min": YEAR_MIN,
        "year_max": YEAR_MAX,
    }
    (OUT_DIR / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    write_excel(final, excluded, stats, query_stats)
    make_figures(final)
    print("DONE final=", stats["kept_final"])


if __name__ == "__main__":
    main()
