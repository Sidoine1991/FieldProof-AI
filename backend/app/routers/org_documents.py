"""Organisation document downloads (PMSF demo pack).

Caller: app.main include_router + frontend Documents module.
No prior org_documents router. Reads whitelist files under
docs/demo_paix_du_monde (no DB writes).
User: plan « page Documents dédiée téléchargement ».
"""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse

from app.db import fetch_one
from app.deps import AuthUser, get_current_user

router = APIRouter(tags=["org-documents"])


def _pack_dir() -> Path:
    here = Path(__file__).resolve()
    for candidate in (
        here.parents[3] / "docs" / "demo_paix_du_monde",
        here.parents[2] / "docs" / "demo_paix_du_monde",
    ):
        if candidate.is_dir():
            return candidate
    raise FileNotFoundError("demo_paix_du_monde pack missing")


PMSF_CATALOG: dict[str, tuple[str, str, str]] = {
    "readme": ("README pack demo", "00_README.md", "text/markdown"),
    "organisation": (
        "Fiche organisation",
        "01_organisation_fiche.md",
        "text/markdown",
    ),
    "document-projet": (
        "Document de projet PMSF-PRCS-2026",
        "02_document_de_projet.md",
        "text/markdown",
    ),
    "convention": (
        "Convention bailleur CONV-PMSF-2026-01",
        "03_convention_bailleur.md",
        "text/markdown",
    ),
    "cadre-logique": (
        "Cadre logique et indicateurs",
        "04_cadre_logique_indicateurs.md",
        "text/markdown",
    ),
    "ptba-2026": ("PTBA 12 mois (2026)", "05_ptba_12_mois.md", "text/markdown"),
    "budget-pays": (
        "Budget par pays (CSV)",
        "06_budget_par_pays.csv",
        "text/csv",
    ),
    "procedures-me": (
        "Procedures suivi-evaluation",
        "07_procedures_me.md",
        "text/markdown",
    ),
    "modele-presence": (
        "Modele fiche de presence",
        "08_modeles/fiche_presence.md",
        "text/markdown",
    ),
    "modele-participants": (
        "Modele liste participants",
        "08_modeles/liste_participants.md",
        "text/markdown",
    ),
    "modele-pv": (
        "Modele PV mediation",
        "08_modeles/pv_mediation.md",
        "text/markdown",
    ),
    "activites-csv": (
        "Jeu de donnees activites (CSV)",
        "09_jeu_donnees_activites.csv",
        "text/csv",
    ),
}


def _org_code(organization_id: str) -> str | None:
    row = fetch_one(
        "SELECT code FROM organizations WHERE id = :id",
        {"id": organization_id},
    )
    return str(row["code"]) if row else None


def _safe_file(rel: str) -> Path:
    pack = _pack_dir().resolve()
    path = (pack / rel).resolve()
    if not str(path).startswith(str(pack)):
        raise HTTPException(status_code=400, detail="Invalid path")
    if not path.is_file():
        raise HTTPException(status_code=404, detail="File not found")
    return path


@router.get("/org-documents")
def list_org_documents(
    user: Annotated[AuthUser, Depends(get_current_user)],
) -> dict:
    code = _org_code(user.organization_id)
    if code != "PMSF-DEMO":
        return {"items": [], "count": 0, "organization_code": code}
    items = [
        {
            "slug": slug,
            "title": title,
            "file_name": Path(rel).name,
            "mime_type": mime,
            "download_path": f"/api/v1/org-documents/{slug}/file",
        }
        for slug, (title, rel, mime) in PMSF_CATALOG.items()
    ]
    return {"items": items, "count": len(items), "organization_code": code}


@router.get("/org-documents/{slug}/file")
def download_org_document(
    slug: str,
    user: Annotated[AuthUser, Depends(get_current_user)],
) -> FileResponse:
    code = _org_code(user.organization_id)
    if code != "PMSF-DEMO":
        raise HTTPException(status_code=404, detail="No documents for organization")
    meta = PMSF_CATALOG.get(slug)
    if not meta:
        raise HTTPException(status_code=404, detail="Unknown document")
    _title, rel, mime = meta
    path = _safe_file(rel)
    return FileResponse(
        path,
        media_type=mime,
        filename=path.name,
        content_disposition_type="attachment",
    )
