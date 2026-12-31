# FieldProof AI — Document de solution

**Supersedes :** aucun doc unique « état des lieux » (complète CDC / Vision / Architecture).
**Liens :** README.md (section Documentation).
**User :** « IL FAU FAIRE UN fichier .md pour documenter notre solution; toute la demarche entrepris ; les livrables deja accomplis ce qui restes »

**Date :** 30 décembre 2026 (maj. repositionnement 1.0)  
**Statut produit :** Prototype M&E/preuves **0.2** ; vision cible **1.0** = pilotage intégré organisations (pas ERP)  
**Principe données :** seed **synthétiques** ; données organisationnelles réelles réservées aux **démos**.

> **Orientation 1.0 (ChatGPT + validation produit) :** passer de « collecter/vérifier les preuves » à « aider l’organisation à piloter engagements, ressources et résultats ».  
> Voir [VISION_FIELDPROOF_1.0.md](VISION_FIELDPROOF_1.0.md) · [POSITIONNEMENT_FIELDPROOF_TRACABILITE.md](POSITIONNEMENT_FIELDPROOF_TRACABILITE.md) · [AUDIT_ECARTS_0.2_vers_1.0.md](AUDIT_ECARTS_0.2_vers_1.0.md) · [adr/README.md](adr/README.md).

---

## 1. Problème adressé

Les ONG (contexte type Bénin : conventions bailleurs, cadres logiques, PTBA OS→R→Action→Activité, rapports, barèmes de performance) gèrent aujourd’hui en silos Excel / Word / Kobo / WhatsApp :

- planification (convention, PTBA, cadre logique) ;
- collecte terrain (activités, photos, GPS) ;
- suivi d’indicateurs ;
- reporting et évaluation / renouvellement.

**Rupture :** les preuves terrain ne remontent pas automatiquement vers le PTBA, le cadre de résultats et les rapports. Une photo ou un GPS n’est jamais une validation automatique.

**Positionnement v0.2 :** M&E + offline-first + chaîne de preuves.  
**Positionnement v1.0 :** OS de pilotage des organisations de développement (planifier → exécuter → documenter → contrôler → rendre compte → décider), avec **finance analytique** liée aux activités — sans remplacer la comptabilité générale.

---

## 2. Démarche entreprise

### 2.1 Cadrage

1. Starter MVP (collecte + sync) promu en dépôt FieldProof AI.
2. Cahier des charges et vision produit M&E complète (réf. LogAlto + artefacts métier Bénin comme **référentiel de forme**, pas comme source de données importée).
3. Décision explicite : **construire l’architecture complète sans migrer les données réelles** ; seed fictif pour tests ; données réelles pour démos ultérieures.

### 2.2 Socle technique

| Couche | Choix |
|--------|--------|
| Frontend | React + TypeScript + Vite + Dexie (IndexedDB) + PWA |
| Backend | FastAPI modulaire + SQLAlchemy |
| Base | SQLite par défaut (portable) ; PostgreSQL optionnel via Docker |
| Sync | `operation_id` UUID, reçus idempotents (`sync_receipts`) |
| Preuves | métadonnées + SHA-256 ; stockage objet = phase ultérieure |

### 2.3 Itérations réalisées

1. **MVP terrain** — activité + GPS + photo offline, sync API.
2. **Contournement infra** — Docker Hub indisponible → fallback SQLite.
3. **Package bibliométrique OpenAlex** — corpus, Excel, figures, rapport Word v2 (volet recherche / justification).
4. **Modèle M&E complet** — schéma SQL organisation → convention → projet → cadre → indicateurs → PTBA → réalisations → preuves → rapports.
5. **API structurée** — routers (catalog, frameworks, ptba, sync, reports, admin).
6. **UI dual-mode** — Terrain (agents) + Admin HQ (S&E) : dashboard, imports canevas, revue, suivi indicateurs, génération rapports + IA heuristique.
7. **Documentation** — architecture, vision, CDC, le présent document de solution.

### 2.4 Règles métier figées

- Preuve : `collected` → sync → revue humaine → `validated` | `rejected` | `needs_info`.
- L’IA **classifie / regroupe / propose** un texte de rapport ; elle **ne valide jamais** une preuve.
- Imports admin = canevas JSON/CSV ; pas d’import massif des fichiers D:.

---

## 3. Architecture cible (résumé)

```
[Mode Terrain]                    [Mode Admin HQ]
 Collecte offline          →      Dashboard / alertes
 IndexedDB + sync          →      Revue preuves
                               →  Suivi indicateurs
                               →  Rapports (+ IA)
                                      ↑
                    Imports canevas (convention, cadre, PTBA…)
```

Chaîne informationnelle :

`Organisation → Convention / Projet → Cadre logique & Indicateurs → PTBA → Réalisation terrain → Preuve → Rapport`

Détail technique : [ARCHITECTURE.md](ARCHITECTURE.md) · Vision produit : [VISION_APP_COMPLETE_ME.md](VISION_APP_COMPLETE_ME.md).

---

## 4. Livrables déjà accomplis

### 4.1 Documentation & recherche

| Livrable | Emplacement |
|----------|-------------|
| Cahier des charges | `docs/CAHIER_DES_CHARGES.md` |
| Vision app M&E complète | `docs/VISION_APP_COMPLETE_ME.md` |
| Architecture technique | `docs/ARCHITECTURE.md` |
| Document de solution (celui-ci) | `docs/SOLUTION_FIELDPROOF.md` |
| Rapport bibliométrique OpenAlex v2 | `docs/reports/FieldProof_AI_Rapport_Bibliometrique_OpenAlex_v2.docx` |
| Base Excel + figures OpenAlex | `docs/reports/biblio_openalex/` |
| Scripts de génération biblio | `docs/reports/build_openalex_biblio.py`, `generate_rapport_biblio_v2.js` |

### 4.2 Backend API (v0.2)

| Livrable | Emplacement / endpoints |
|----------|-------------------------|
| Config + DB + DDL M&E | `backend/app/config.py`, `db.py` |
| Contrats Pydantic | `backend/app/schemas.py` |
| Entrée FastAPI | `backend/app/main.py` |
| Catalog (orgs, donors, conventions, projects) | `/api/v1/...` |
| Cadre logique & indicateurs | `/api/v1/frameworks`, `/indicators`, … |
| PTBA hiérarchique | `/api/v1/ptbas`, `/ptba-nodes` |
| Sync offline | `/api/v1/sync/activities`, `/sync/evidences` |
| Rapports CRUD | `/api/v1/reports` |
| Admin : dashboard, revue, tracking, imports, generate / ai-enrich | `/api/v1/admin/...` |
| Service IA rapports + citations (heuristique / LLM optionnel) | `backend/app/services/report_ai.py` (v2 `citations[]`) |
| Canevas IFRIZ/PADAAM (PTBA + indicateurs) | `backend/fixtures/ifriz_padaam_2026_canevas.json` · `seed_demo` / import Admin `nodes[]` |
| Seed démo synthétique | `backend/app/seed_demo.py` |

### 4.3 Frontend

| Livrable | Emplacement |
|----------|-------------|
| Collecte terrain offline (GPS, photo, hash, sync) | `frontend/src/` (`App.tsx`, `db.ts`, `sync.ts`, …) |
| Bascule Terrain \| Admin | `frontend/src/App.tsx` |
| Admin : dashboard, imports, revue, indicateurs, rapports+IA | `frontend/src/admin/AdminApp.tsx` |
| Client API | `frontend/src/api.ts` |

### 4.4 Fonctionnel démontrable aujourd’hui

- Enregistrer une activité hors ligne puis synchroniser.
- Voir l’activité côté Admin (dashboard).
- Importer un canevas JSON/CSV.
- Valider / rejeter une preuve dans la file S&E.
- Consulter le tableau de suivi des indicateurs (seed démo).
- Générer un brouillon de rapport avec classification / regroupement / résumé heuristique.

**URLs locales :** app http://127.0.0.1:5173/ · API http://127.0.0.1:8000/docs

---

## 5. Ce qui reste à faire (aligné Vision 1.0)

Voir détail écarts : [AUDIT_ECARTS_0.2_vers_1.0.md](AUDIT_ECARTS_0.2_vers_1.0.md).

### 5.0 Phase 0 — Architecture (en cours / immédiat)

| Élément | Statut |
|---------|--------|
| Vision 1.0 | Fait |
| Audit écarts 0.2→1.0 | Fait |
| ADR (monolithe, tenant, Postgres, finance, IA) | Fait (`docs/adr/`) |
| Modèle de données finance 1.0 | Fait (`MODELE_DONNEES_1.0.md`) |
| Matrice RBAC | Fait (`RBAC_MATRICE.md`) |

### 5.1 Phase 1 — Fondation technique

**Fait (0.3) :** Auth JWT/RBAC · tables users/memberships/audit · Admin protégé · login frontend · org depuis session · device UUID · scaffold Alembic · migration `0001_auth_audit` · storage local preuves (`storage_root`) · tests pytest auth/storage.

**Reste :** PostgreSQL en référence prod · CI GitHub Actions · S3-compatible (remplacer backend local).

### 5.2 Phase 2 — Pilotage ops + finance

**Fait (0.5) :** tables finance (budgets / versions / lignes / engagements / dépenses / paiements) · API `/api/v1/budgets*` + execution-overview · sync activité avec `ptba_node_id` obligatoire et validé · seed budget lié PTBA · Admin onglet Budget · collecte terrain sélecteur PTBA · Alembic `0002_finance` · tests `test_finance`.

**Reste :** conventions enrichies (clauses / tranches) · alertes écart physique/financier avancées.

### 5.3 Phase 3 — Terrain étendu + indicateurs auto

**Fait (0.6) :** bénéficiaires · présences · form_templates / form_submissions · API fielddata · `POST /indicators/compute` (présences / activités → `indicator_values` computed) · Admin onglets Bénéficiaires + Recalculer · Alembic `0003_field_ext` · seed field · tests `test_fielddata`.

### 5.4 Phase 4 — Reporting workflows + alertes + IA

**Fait (0.7) :** workflow rapports (`draft→in_review→approved→published` + `report_approvals`) · scan alertes (preuves / finance / indicateurs / brouillons) · 5 assistants IA traçables (sources, période, limites, confiance &lt; 1, journal `ai_runs`) · Admin onglets Alertes + Assistants IA · Alembic `0004_phase4` · tests `test_phase4`.

**Reste léger :** saisie formulaire offline Dexie · LLM optionnel branché sur assistants.

### 5.4b Organization Intelligence + bailleur + feedback (0.8)

**Fait (0.8) :** décisions stratégiques figées (`DECISIONS_STRATEGIQUES_1.0.md`) · `GET /organization-intelligence` (8 questions) · tables `donor_deliverables` / `community_feedback` · API CRUD statut · Admin onglet **Pilotage org** · Alembic `0005_org_intel` · seed orgintel · tests `test_orgintel`.

**Reste :** profondeur feedback (boucle fermée terrain) · pièces manquantes auto liées aux livrables · pilote ONG réelle.

### 5.5 Phase 5 — Pilote & industrialisation

Backlog priorisé : [`PHASE5_BACKLOG_AGENTS_ME.md`](PHASE5_BACKLOG_AGENTS_ME.md) (pièces↔livrables, Data Quality+, Postgres path, reporting cité, prévision indicateurs, feedback terrain, JWT cookie).

Android (Capacitor) · backups · multi-org réel · enrichissement feedback communautaire.

### 5.5b Revue agents + écarts marché (0.8.1)

**Correctifs P0 appliqués :** sync authentifié + isolation tenant · orgintel FK/404 · secrets refusés hors `dev`/`test` · isolation pytest (`rebind_engine`) · Admin Pilotage a11y (`aria-selected`) · sync preuves non silencieuse · 401 → clear session.

### 5.5c Phase 5 P0 produit (0.9)

**Fait :** `deliverable_requirements` + checklist Admin · Data Quality Agent+ (activités sans preuve/présence, livrables incomplets) · alertes DQ · money `NUMERIC(18,2)` + une version budget courante · Alembic `0006` · tests `test_phase5_p0`.

**Cartographie vs agents M&E marché (inspiration, pas install) :**

| Capacité marché | Exemple | FieldProof |
|-----------------|---------|------------|
| Portfolio Copilot (8 questions) | Zoriva | Fait — Org Intelligence |
| Reporting bailleur traçable | ReportsAI / Pendo | Socle livrables + assistants heuristiques |
| Q&A sources + HITL | Vecta | Doctrine HITL ; pas encore Q&A docs |
| Data quality / anomalies | Zoriva DQ, eSuivi | Alertes + preuves ; outliers sync restants |
| Prévision on-track | eSuivi | Backlog Phase 5 |
| Virtual M&E consultant | Indicata | Assistants Phase 4 (heuristique) |

### 5.6 Hors scope

- ERP comptable / paie / RH / achats complets  
- Migration silencieuse des dossiers D:  
- Auto-validation preuves ou dépenses par l’IA


---

## 6. Démarrage rapide

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
python -m app.seed_demo

cd ..\frontend
npm run dev -- --host 127.0.0.1 --port 5173
```

Puis : **Terrain** pour collecter · **Admin** pour piloter.

---

## 7. Synthèse

| Dimension | État |
|-----------|------|
| Vision M&E 0.2 + CDC | Fait |
| Vision pilotage 1.0 + audit écarts + ADR | Fait (docs) |
| Architecture M&E démontrable (Terrain + Admin) | Fait (code 0.2) |
| Collecte offline + sync + preuves | Fait |
| Auth JWT + storage local + Alembic | Fait (Phase 1 / 0.4) |
| Finance analytique + liaison PTBA | Fait (Phase 2 / 0.5) |
| Bénéficiaires / formulaires / indicateurs auto | Fait (Phase 3 / 0.6) |
| Workflows rapports + alertes + 5 assistants IA | Fait (Phase 4 / 0.7) |
| Organization Intelligence + livrables + feedback | Fait (0.8) |
| Revue sécurité/sync P0 + isolation tests | Fait (0.8.1) |
| Postgres prod / S3 / CI | Restant |
| Données réelles | Démos seulement |

**Ne pas réécrire le socle.** Suite utile : [`PHASE5_BACKLOG_AGENTS_ME.md`](PHASE5_BACKLOG_AGENTS_ME.md) — pilote ONG sans ERP.

---

*À mettre à jour à chaque jalon P1–P5.*
