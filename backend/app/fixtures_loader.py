"""Load convention canevas fixtures (IFRIZ/PADAAM form).

Caller: seed_demo.seed / admin import helpers. No prior fixtures_loader.
Reads backend/fixtures/*.json (canevas structure); writes nothing.
User: « OK fais le mais deja je veux que u utilises nos conventions, u importes ce quon ai vraiment de realistique »
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures"
IFRIZ_CANEVAS = FIXTURES_DIR / "ifriz_padaam_2026_canevas.json"


@lru_cache(maxsize=4)
def load_ifriz_canevas() -> dict[str, Any]:
    raw = IFRIZ_CANEVAS.read_text(encoding="utf-8")
    return json.loads(raw)


def walk_ptba_nodes(
    nodes: list[dict[str, Any]],
    parent_path: tuple[str, ...] = (),
) -> list[tuple[tuple[str, ...], dict[str, Any]]]:
    """Flatten nested PTBA tree as (path_codes, node_dict)."""
    out: list[tuple[tuple[str, ...], dict[str, Any]]] = []
    for node in nodes:
        code = str(node.get("code") or "")
        path = parent_path + (code,)
        out.append((path, node))
        children = node.get("children") or []
        if children:
            out.extend(walk_ptba_nodes(children, path))
    return out
