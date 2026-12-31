# Architecture FieldProof AI — M&E complète

**Supersedes :** ancienne note sync-only ; enrichi Mode Admin + pipeline rapports/IA.
**Liens :** README.md, docs/VISION_APP_COMPLETE_ME.md, docs/CAHIER_DES_CHARGES.md.
**Principe :** architecture complète sans importer les données organisationnelles réelles. Seed **synthétique** pour tests ; données réelles réservées aux **démos**.

## Deux modes UI

| Mode | Public | Rôle |
|------|--------|------|
| **Terrain** | Agents terrain | Collecte offline (GPS/photo), sync idempotente |
| **Admin** | S&E / HQ | Dashboard, imports, revue preuves, indicateurs, rapports + IA |

Bascule en tête d’app (`Terrain | Admin`) — rôle simulé (pas d’auth JWT encore).

```
Terrain: collecte → IndexedDB → sync
Admin:   import canevas → revue preuves → indicateurs → rapport (+ IA)
```

## Couches

| Couche | Emplacement | Rôle |
|--------|-------------|------|
| Config | `backend/app/config.py` | URL DB, CORS, version |
| Schéma SQL | `backend/app/db.py` | DDL portable + helpers |
| Contrats API | `backend/app/schemas.py` | Pydantic M&E + admin |
| Routers | `backend/app/routers/` | catalog, frameworks, ptba, sync, reports, **admin** |
| Services | `backend/app/services/report_ai.py` | Classification, regroupement, résumé IA |
| Entrée | `backend/app/main.py` | FastAPI |
| Seed | `backend/app/seed_demo.py` | Données fictives |
| UI Terrain | `frontend/src/App.tsx` | Collecte + listes modules |
| UI Admin | `frontend/src/admin/AdminApp.tsx` | Dashboard, imports, revue, indicateurs, rapports |

## Modèle de données

```
Organisation → Donor / Convention → Project
  → Results framework → RF nodes → Indicators (targets / values)
  → PTBA → PTBA nodes (OS → R → Action → Activité)
       → Activity realizations → Evidences (review_status)
  → Reports (payload_json = sections + ai_*)
```

## API

### Métier `/api/v1`

- Catalog, frameworks, PTBA, sync activités/preuves, reports CRUD, `/health`

### Admin `/api/v1/admin`

- `GET /dashboard` — KPI + alertes + activités récentes
- `GET /evidences` · `POST /evidences/{id}/review` — file S&E
- `GET /indicator-tracking` — baseline / cible / réalisé / écart
- `POST /imports/{kind}` — `convention|project|framework|ptba|indicators` (JSON/CSV canevas)
- `POST /reports/generate` — brouillon depuis preuves **validated** + indicateurs
- `POST /reports/{id}/ai-enrich` — classification + regroupement + résumé

## Pipeline rapports / IA

1. Preuves **validated** + activités sync
2. Regroupement par période (YYYY-MM)
3. Classification règles (formation, visite, livraison, contrat, reunion, autre)
4. Snapshot indicateurs
5. Sections brouillon + `ai_summary` / `ai_tags`
6. Si `OPENAI_API_KEY` → résumé LLM ; sinon heuristique
7. **Humain** valide preuve et rapport — l’IA ne valide jamais

## Sync offline-first

1. IndexedDB + `operation_id`
2. POST idempotent → `sync_receipts`
3. `review_status` : collected → (revue) → validated | rejected | needs_info

## Démarrage

```bash
cd backend
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
python -m app.seed_demo

cd frontend
npm run dev
```

App : http://127.0.0.1:5173/ · API docs : http://127.0.0.1:8000/docs

## Hors scope

- Migration dossiers réels (D:)
- Auth / RBAC production
- Alembic, object storage, cartes PostGIS
