"""One-shot: attach visual demo evidence for Admin dashboard gallery.

Caller: CLI `python -m` or direct `python _seed_demo_evidence_file.py`.
No prior helper. Writes storage file + updates evidences.storage_key/mime.
User: « sur le tableau de brd il manque ... photo parlat issus des preuve »
"""

from __future__ import annotations

from app.db import execute, fetch_one, init_db
from app.seed_demo import DEMO_EVIDENCE_ID, ORG_ID
from app.services import storage as object_storage

SVG = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="640" height="420" viewBox="0 0 640 420">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#2f5d4a"/>
      <stop offset="100%" stop-color="#7a9b6e"/>
    </linearGradient>
  </defs>
  <rect width="640" height="420" fill="url(#g)"/>
  <rect x="24" y="24" width="592" height="372" rx="18"
        fill="rgba(255,255,255,0.12)" stroke="rgba(255,255,255,0.35)"/>
  <text x="48" y="90" fill="#f4f7f2" font-family="Georgia, serif" font-size="28">
    Preuve terrain · CEP
  </text>
  <text x="48" y="140" fill="#e8f0e6" font-family="Segoe UI, sans-serif" font-size="18">
    Mission suivi conseil agricole
  </text>
  <text x="48" y="190" fill="#d7e6d4" font-family="Segoe UI, sans-serif" font-size="15">
    GPS 7.178 N · 2.083 E · statut validated
  </text>
  <text x="48" y="240" fill="#c5d9c1" font-family="Segoe UI, sans-serif" font-size="14">
    FieldProof AI — aperçu démo (pas une photo nominative)
  </text>
  <circle cx="520" cy="300" r="48" fill="rgba(232,176,74,0.85)"/>
  <text x="520" y="308" text-anchor="middle" fill="#1e2f28"
        font-family="Segoe UI, sans-serif" font-size="14" font-weight="700">OK</text>
</svg>
"""


def main() -> None:
    init_db()
    key = object_storage.evidence_key(ORG_ID, DEMO_EVIDENCE_ID)
    dest = object_storage.resolve_path(key)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(SVG, encoding="utf-8")
    execute(
        """
        UPDATE evidences
        SET storage_key = :k, mime_type = :m, file_name = :f
        WHERE id = :id
        """,
        {
            "k": key,
            "m": "image/svg+xml",
            "f": "cep_suivi_demo_validated.svg",
            "id": DEMO_EVIDENCE_ID,
        },
    )
    row = fetch_one(
        "SELECT storage_key, mime_type, file_name FROM evidences WHERE id = :id",
        {"id": DEMO_EVIDENCE_ID},
    )
    print("demo evidence file OK", row, dest.exists())


if __name__ == "__main__":
    main()
