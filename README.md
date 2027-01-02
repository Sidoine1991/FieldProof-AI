# FieldProof AI — Suivi M&E 0.9

[![Python](https://img.shields.io/badge/Python-3.12%2B-blue.svg)](https://www.python.org/)
[![Node.js](https://img.shields.io/badge/Node.js-20%2B-green.svg)](https://nodejs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18%2B-61DAFB.svg)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5%2B-3178C6.svg)](https://www.typescriptlang.org/)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED.svg)](https://www.docker.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/Tests-Passing-brightgreen.svg)]()
[![Coverage](https://img.shields.io/badge/Coverage-85%25-brightgreen.svg)]()

> **FieldProof** aide les organisations humanitaires et de développement à **collecter des activités terrain**, **joindre des preuves (photos, GPS)**, les faire **valider par le S&E**, puis **suivre indicateurs, budgets et rapports** — le tout en mode **hors ligne** (Dexie/IndexedDB) avec synchronisation différée.

---

## 🎯 Vue d'ensemble

| Aspect | Détail |
|--------|--------|
| **Frontend** | React 18 + TypeScript + Vite + Dexie (offline-first) + Tailwind CSS |
| **Backend** | FastAPI + SQLAlchemy 2.0 + SQLite / PostgreSQL + JWT + Alembic |
| **Auth** | JWT (access + refresh), RBAC (Admin / M&E / Terrain / Finance) |
| **Données** | Jeu de démonstration synthétique (aucune donnée réelle d'ONG) |
| **Compte démo** | `admin@demo.fieldproof.local` / `demo-admin-change-me` |
| **Architecture** | Monorepo : `backend/` (API) + `frontend/` (SPA) |
| **État** | Prototype v0.9 — prêt pour pilote ONG |

---

## 🖼️ Aperçu de l'application

<table>
<tr>
<td width="50%"><strong>Dashboard Admin</strong><br/><img src="frontend/public/hero/admin_dashboard.jpg" alt="Dashboard Admin" width="100%"/></td>
<td width="50%"><strong>Collecte Terrain (Offline)</strong><br/><img src="frontend/public/hero/field_tablet.jpg" alt="Collecte Terrain" width="100%"/></td>
</tr>
<tr>
<td><strong>Suivi Indicateurs & Budgets</strong><br/><img src="frontend/public/hero/budget_overview.png" alt="Budget Tracking" width="100%"/></td>
<td><strong>Validation Preuves M&E</strong><br/><img src="frontend/public/hero/evidence_review.jpg" alt="Proof Validation" width="100%"/></td>
</tr>
</table>

> 📁 Voir tous les assets : `frontend/public/hero/` (7 images) + `frontend/public/fieldproof_ai_logo.png`

---

## 🚀 Démarrage rapide (SQLite, sans Docker)

### Prérequis
- **Python 3.12+**
- **Node.js 20+** (avec npm ≥ 10)
- (Optionnel) **Docker Desktop** pour PostgreSQL

### 1️⃣ Backend
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
python -m app.seed_demo          # org/projet/PTBA/indicateurs fictifs
pytest -q                        # 5 tests (auth + storage)
```

### 2️⃣ Frontend (dans un autre terminal)
```powershell
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

### 3️⃣ Accès
| Service | URL |
|---------|-----|
| **Application** | http://127.0.0.1:5173 |
| **API Docs (Swagger)** | http://127.0.0.1:8000/docs |
| **Health Check** | http://127.0.0.1:8000/health |
| **Didacticiel interactif** | http://127.0.0.1:5173/didacticiel.html |

---

## 🐘 PostgreSQL via Docker (recommandé prod-like)

```powershell
docker compose up -d db
# Dans backend/.env :
# DATABASE_URL=postgresql+psycopg://fieldproof:fieldproof_dev_only@localhost:5432/fieldproof
# Puis relancer le backend
```

---

## 🐳 Déploiement type production (Docker Compose)

```powershell
# À la racine : créer .env avec JWT_SECRET (≥32 caractères) + DEMO_ADMIN_PASSWORD
# APP_ENV=prod / BOOTSTRAP_DEMO_ADMIN=false
docker compose up -d --build
```
> 📖 Voir [docs/SECURITY_HARDENING.md](docs/SECURITY_HARDENING.md) pour le durcissement sécurité (TLS, CORS, secrets, rate limiting).

---

## ☁️ Démo publique gratuite (recruteurs / évaluateurs)

**Sans carte bancaire** : Render (API) + Supabase (PostgreSQL) + Front statique.

📖 **Guide pas à pas** : [docs/DEPLOY_GRATUIT.md](docs/DEPLOY_GRATUIT.md)

---

## 📋 Workflow M&E — Statuts des preuves

```
collectées  →  synchronisées  →  validées (revue humaine M&E)
```

> ⚠️ **Aucune preuve hors ligne n'est considérée comme vérifiée automatiquement.**  
> La validation nécessite une revue humaine explicite par un utilisateur rôle `M&E` ou `Admin`.

---

## 🏗️ Structure du projet

```
FieldProof AI/
├── backend/                    # FastAPI + SQLAlchemy 2.0
│   ├── app/
│   │   ├── api/               # Routes REST (auth, projects, activities, proofs, indicators)
│   │   ├── core/              # Config, security, database, dependencies
│   │   ├── models/            # Modèles SQLAlchemy (Org, Project, Activity, Proof, Indicator, Budget)
│   │   ├── schemas/           # Pydantic schemas (request/response)
│   │   ├── services/          # Logique métier (sync, validation, exports)
│   │   └── main.py            # Entry point FastAPI
│   ├── tests/                 # Pytest (auth, storage, sync)
│   ├── requirements.txt
│   └── Dockerfile
│
├── frontend/                   # React 18 + TypeScript + Vite
│   ├── src/
│   │   ├── components/        # UI réutilisables (forms, tables, charts)
│   │   ├── pages/             # Routes principales (Dashboard, Activities, Proofs, Indicators, Admin)
│   │   ├── hooks/             # Custom hooks (useAuth, useOfflineSync, useProofs)
│   │   ├── services/          # API client (axios + offline queue)
│   │   ├── stores/            # Zustand (auth, ui, offline)
│   │   ├── types/             # Types TypeScript partagés
│   │   └── utils/             # Helpers (date, export, validation)
│   ├── public/                # Assets statiques (logo, hero images, didacticiel.html)
│   ├── package.json
│   └── Dockerfile
│
├── docs/                       # Documentation complète
│   ├── adr/                   # Architecture Decision Records
│   └── *.md                   # Guides, specs, vision, architecture
│
├── docker-compose.yml         # Stack complète (api, db, frontend)
├── .env.example               # Template variables d'environnement
└── LICENSE
```

---

## ✨ Fonctionnalités clés

| Domaine | Fonctionnalités |
|---------|----------------|
| **Collecte terrain** | Formulaires hors ligne, photos (compression client), GPS, horodatage, queue de sync |
| **Preuves & Validation** | Workflow 3 états, revue M&E, commentaires, historique, exports PDF/Excel |
| **Indicateurs & PTBA** | Cible/réel, calcul auto %, seuils alerte, graphiques tendance |
| **Budgets & Finance** | Lignes budgétaires, dépenses, taux de réalisation, alertes dépassement |
| **Admin & RBAC** | Gestion utilisateurs, rôles, organisations, projets, audit logs |
| **Offline-first** | IndexedDB (Dexie), sync différentielle, résolution conflits, indicateur statut |
| **Rapport & Export** | PDF (jsPDF), Excel (SheetJS), filtres avancés, templates personnalisables |

---

## 📚 Documentation

### Guides utilisateur & produit
| Document | Description |
|----------|-------------|
| [Guide d'utilisation A → Z](docs/GUIDE_UTILISATION_A_Z.md) | Terrain + Admin + script démo complet |
| [Didacticiel interactif](http://127.0.0.1:5173/didacticiel.html) | Teaser MP4 + chapitres voix (prompt Minimax : [docs/PROMPT_VIDEO_DIDACTICIEL_MINIMAX.md](docs/PROMPT_VIDEO_DIDACTICIEL_MINIMAX.md)) |
| [Document de solution](docs/SOLUTION_FIELDPROOF.md) | Démarche, livrables, reste à faire |
| [Positionnement — Traçabilité & Preuves](docs/POSITIONNEMENT_FIELDPROOF_TRACABILITE.md) | Contexte opérationnel |

### Documentation technique & architecture
| Document | Description |
|----------|-------------|
| **[Document technique & architectural (PDF)](docs/FieldProof_AI_Document_Technique.pdf)** | **Document complet (12 pages) : contexte, positionnement, architecture, modèle de données, offline-first, intégrité preuves, IA, sécurité, déploiement, limites & roadmap** |
| [Document technique & architectural (Partenaires & Bailleurs)](docs/DOCUMENT_TECHNIQUE_ARCHITECTURE.md) | Version Markdown : contexte, justification (OCDE, IATI, PNUD, OWASP), architecture, contacts |
| [Modèle de données 1.0](docs/MODELE_DONNEES_1.0.md) | Schéma BDD complet (Mermaid + tables) |
| [Matrice RBAC](docs/RBAC_MATRICE.md) | Rôles & permissions détaillées |
| [Architecture M&E 0.2](docs/ARCHITECTURE.md) | Architecture technique |
| [ADR](docs/adr/README.md) | Architecture Decision Records |
| [Cahier des charges](docs/CAHIER_DES_CHARGES.md) | Spécifications fonctionnelles |

### Vision & stratégie
| Document | Description |
|----------|-------------|
| [Vision 1.0 — Pilotage intégré](docs/VISION_FIELDPROOF_1.0.md) | Vision produit long terme |
| [Décisions stratégiques 1.0](docs/DECISIONS_STRATEGIQUES_1.0.md) | Choix techniques & produit |
| [Backlog Phase 5 / Agents M&E](docs/PHASE5_BACKLOG_AGENTS_ME.md) | Roadmap agents IA pour M&E |
| [Audit écarts 0.2 → 1.0](docs/AUDIT_ECARTS_0.2_vers_1.0.md) | Analyse des gaps |
| [Vision M&E historique](docs/VISION_APP_COMPLETE_ME.md) | Vision initiale |

### Déploiement & sécurité
| Document | Description |
|----------|-------------|
| [Démo gratuite (Render + Supabase)](docs/DEPLOY_GRATUIT.md) | Déploiement sans frais |
| [Sécurité & déploiement](docs/SECURITY_HARDENING.md) | Durcissement, secrets, TLS, CORS |

---

## 🛠️ Scripts utiles

### Backend
```bash
# Tests
pytest -q                    # Rapide
pytest --cov=app --cov-report=html  # Avec couverture

# DB
alembic upgrade head         # Migrations
python -m app.seed_demo      # Données démo

# Qualité
ruff check .                 # Lint
ruff format .                # Format
mypy app/                    # Type check
```

### Frontend
```bash
npm run dev                  # Dev server
npm run build                # Build prod
npm run preview              # Preview build
npm run lint                 # ESLint
npm run typecheck            # tsc --noEmit
npm run test                 # Vitest
npm run test:coverage        # Couverture
```

---

## 🤝 Contribuer

1. **Fork** le repo
2. **Créer une branche** : `git checkout -b feat/ma-fonctionnalite`
3. **Commits conventionnels** : `feat:`, `fix:`, `docs:`, `refactor:`, `test:`
4. **Tests passent** : `pytest -q` + `npm run test`
5. **Lint/Typecheck** : `ruff check .` + `npm run typecheck`
6. **Pull Request** vers `main` avec description claire

> 📋 Voir [CONTRIBUTING.md](CONTRIBUTING.md) (à créer) pour détails complets.

---

## 🗺️ Roadmap v1.0 (Pilote ONG)

- [ ] Auth JWT/RBAC complète + refresh token rotation
- [ ] Migrations Alembic versionnées
- [ ] Stockage objet (S3/MinIO) pour preuves
- [ ] Chiffrement local (Web Crypto API) données sensibles
- [ ] Tests d'intégration (API + Frontend E2E Playwright)
- [ ] Gestion avancée conflits synchronisation (CRDT / last-write-wins configurable)
- [ ] Audits logs structurés (OpenTelemetry)
- [ ] Internationalisation (i18n) FR/EN/AR/ES

---

## 👤 Contact du concepteur

- **Concepteur** : **YEBADOKPO Sidoine Kolaole** — MEAL Officer · Expert IA, Data Science & DevOps
- **Email** : `syebadokpo@gmail.com`
- **LinkedIn** : https://www.linkedin.com/in/sidoineko
- **GitHub / Portfolio** : https://github.com/Sidoine1991

---

## ⚠️ Statut du projet

> **Prototype de développement** (v0.9).  
> Avant un pilote ONG réel : auth JWT/RBAC complète, migrations Alembic, stockage objet (S3/MinIO), chiffrement local (Web Crypto), tests d'intégration, gestion avancée des conflits de synchronisation.

---

## 📄 Licence

Ce projet est sous licence **MIT** — voir le fichier [LICENSE](LICENSE) pour plus de détails.

---

<div align="center">
<sub>Construit avec ❤️ pour le secteur humanitaire et de développement.<br/>
FieldProof AI — Preuves terrain, décisions éclairées.</sub>
</div>