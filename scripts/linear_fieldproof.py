#!/usr/bin/env python3
"""FieldProof ↔ Linear via clé API (sans OAuth MCP).

Appelé en CLI (whoami / teams / bootstrap). Aucun script Linear équivalent
dans le repo. Lit LINEAR_API_KEY (env ou .linear.env). Écrit issues/projet
via GraphQL api.linear.app.
User: « TROUVONS AUTRE MOYEN »
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
API = "https://api.linear.app/graphql"


def _load_key() -> str:
    key = (os.environ.get("LINEAR_API_KEY") or "").strip()
    env_file = ROOT / ".linear.env"
    if not key and env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() == "LINEAR_API_KEY":
                key = v.strip().strip('"').strip("'")
                break
    if not key or key.startswith("lin_api_xxx"):
        raise SystemExit(
            "Clé manquante. Créez une API key Linear, puis :\n"
            "  1) copiez .linear.env.example → .linear.env\n"
            "  2) collez LINEAR_API_KEY=lin_api_...\n"
            "  3) relancez cette commande"
        )
    return key


def gql(query: str, variables: dict | None = None) -> dict:
    payload = json.dumps({"query": query, "variables": variables or {}}).encode()
    req = urllib.request.Request(
        API,
        data=payload,
        headers={
            "Authorization": _load_key(),
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")
        raise SystemExit(f"HTTP {e.code}: {detail}") from e
    if body.get("errors"):
        raise SystemExit(json.dumps(body["errors"], indent=2, ensure_ascii=False))
    return body["data"]


def cmd_whoami() -> None:
    data = gql("{ viewer { id name email } organization { id name urlKey } }")
    print(json.dumps(data, indent=2, ensure_ascii=False))


def cmd_teams() -> None:
    data = gql("{ teams { nodes { id key name } } }")
    for t in data["teams"]["nodes"]:
        print(f"{t['key']}\t{t['id']}\t{t['name']}")


BOOTSTRAP_ISSUES = [
    {
        "title": "Réécriture textes FR (UI publique)",
        "description": (
            "Rendre les textes de l'app plus clairs et naturels "
            "(moins de tournures type IA). Portée : Terrain, Admin, page Pourquoi."
        ),
    },
    {
        "title": "Brancher le dépôt local à Linear (API key)",
        "description": (
            "Sans OAuth MCP. Utiliser scripts/linear_fieldproof.py + .linear.env. "
            "Optionnel : Bearer dans ~/.cursor/mcp.json."
        ),
    },
    {
        "title": "Initialiser Git + remote pour FieldProof AI",
        "description": (
            "Le dossier local n'a pas encore de .git. Créer le dépôt et un remote "
            "avant de lier les agents cloud Linear/Cursor."
        ),
    },
    {
        "title": "Docs publics (GUIDE / POSITIONNEMENT) en français digeste",
        "description": (
            "Reprendre les docs destinées au public / partenaires avec le même ton "
            "simple que l'UI."
        ),
    },
]


def cmd_bootstrap() -> None:
    teams = gql("{ teams { nodes { id key name } } }")["teams"]["nodes"]
    if not teams:
        raise SystemExit("Aucun team Linear accessible avec cette clé.")
    team = teams[0]
    print(f"Team : {team['key']} — {team['name']}")

    existing = gql(
        """
        query($filter: ProjectFilter) {
          projects(filter: $filter, first: 10) {
            nodes { id name url }
          }
        }
        """,
        {"filter": {"name": {"eqIgnoreCase": "FieldProof AI"}}},
    )["projects"]["nodes"]

    if existing:
        project = existing[0]
        print(f"Projet déjà là : {project['name']} — {project.get('url')}")
        project_id = project["id"]
    else:
        created = gql(
            """
            mutation($input: ProjectCreateInput!) {
              projectCreate(input: $input) {
                success
                project { id name url }
              }
            }
            """,
            {
                "input": {
                    "name": "FieldProof AI",
                    "description": (
                        "Suivi M&E offline-first : terrain, preuves, revue S&E, "
                        "rapports. Workspace local Windows."
                    ),
                    "teamIds": [team["id"]],
                }
            },
        )["projectCreate"]
        if not created.get("success"):
            raise SystemExit(f"Échec création projet : {created}")
        project = created["project"]
        project_id = project["id"]
        print(f"Projet créé : {project['name']} — {project.get('url')}")

    for item in BOOTSTRAP_ISSUES:
        out = gql(
            """
            mutation($input: IssueCreateInput!) {
              issueCreate(input: $input) {
                success
                issue { id identifier url title }
              }
            }
            """,
            {
                "input": {
                    "teamId": team["id"],
                    "projectId": project_id,
                    "title": item["title"],
                    "description": item["description"],
                }
            },
        )["issueCreate"]
        issue = out.get("issue") or {}
        print(f"  + {issue.get('identifier')} {issue.get('title')} — {issue.get('url')}")


def main() -> None:
    if len(sys.argv) < 2 or sys.argv[1] in {"-h", "--help"}:
        print(__doc__)
        raise SystemExit(0)
    cmd = sys.argv[1]
    if cmd == "whoami":
        cmd_whoami()
    elif cmd == "teams":
        cmd_teams()
    elif cmd == "bootstrap":
        cmd_bootstrap()
    else:
        raise SystemExit(f"Commande inconnue : {cmd}")


if __name__ == "__main__":
    main()
