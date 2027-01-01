# FieldProof AI — suivi M&E 0.9

FieldProof aide une organisation à noter les activités sur le terrain, joindre
des preuves (photos), les faire valider par le S&E, puis suivre indicateurs,
budget et rapports.

- **Frontend** : React, TypeScript, Vite, Dexie (mode hors ligne)
- **Backend** : FastAPI, SQLite ou PostgreSQL, authentification JWT
- **Données** : jeu de démonstration (pas de données réelles d’ONG)
- **Compte démo :** `admin@demo.fieldproof.local` / `demo-admin-change-me`

## Démo publique gratuite (recruteurs)

Sans carte bancaire : **Render (API)** + **Supabase (Postgres)** + front static.  
Guide pas à pas : [docs/DEPLOY_GRATUIT.md](docs/DEPLOY_GRATUIT.md).

Les liens `127.0.0.1` ci-dessous sont **uniquement pour le développement local**.

## Où trouver le contenu « produit »

| Contenu | Emplacement |
|---------|-------------|
| Page **Pourquoi** (texte + images) | `frontend/src/PurposeBubble.tsx` — visible dans l’app (onglet Pourquoi / bouton ?) |
| Images illustratives | `frontend/public/hero/` (terrain, admin, budget, planning…) |
| Logo | `frontend/public/fieldproof_ai_logo.png` |
| **Teaser** vidéo | `frontend/public/fieldproof_ai_didacticiel_teaser.mp4` |
| Didacticiel HTML | `frontend/public/didacticiel.html` → http://127.0.0.1:5173/didacticiel.html |
| Positionnement / solution | [`docs/POSITIONNEMENT_FIELDPROOF_TRACABILITE.md`](docs/POSITIONNEMENT_FIELDPROOF_TRACABILITE.md), [`docs/SOLUTION_FIELDPROOF.md`](docs/SOLUTION_FIELDPROOF.md) |
| Guide A → Z | [`docs/GUIDE_UTILISATION_A_Z.md`](docs/GUIDE_UTILISATION_A_Z.md) |

Sur GitHub, ouvrez le dossier `frontend/public/` et `docs/` — le README seul n’affiche pas ces fichiers.

## Prérequis (Windows)

- Python 3.12+
- Node.js 20+
- Docker Desktop (optionnel — PostgreSQL). Le MVP tourne aussi en SQLite.

## Démarrage rapide (SQLite, sans Docker)

```powershell
# Backend
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
python -m app.seed_demo   # org/projet/PTBA/indicateurs fictifs (pas de données réelles)
pytest -q                 # auth + storage (5 tests)

# Frontend (autre terminal)
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

## PostgreSQL via Docker (quand Hub accessible)

```powershell
docker compose up -d db
# Puis dans backend/.env :
# DATABASE_URL=postgresql+psycopg://fieldproof:fieldproof_dev_only@localhost:5432/fieldproof
```

## API Docker (prod-like, 1 worker)

```powershell
# À la racine : créer .env avec JWT_SECRET (≥32) + DEMO_ADMIN_PASSWORD
# APP_ENV=prod / BOOTSTRAP_DEMO_ADMIN=false
docker compose up -d --build
```

Voir [docs/SECURITY_HARDENING.md](docs/SECURITY_HARDENING.md).

- API docs : http://127.0.0.1:8000/docs
- Health : http://127.0.0.1:8000/health
- App : http://127.0.0.1:5173 (ou 5174 si le port est pris)

## Statuts des preuves

`collectées` → `synchronisées` → `validées` (revue humaine). Aucune preuve hors ligne n'est considérée comme vérifiée automatiquement.

## Documentation

- [**Document technique & architectural (Partenaires & Bailleurs)**](docs/DOCUMENT_TECHNIQUE_ARCHITECTURE.md) — contexte, justification (OCDE, IATI, PNUD, OWASP), architecture et contacts
- [**Guide d’utilisation A → Z** (Terrain + Admin + script démo)](docs/GUIDE_UTILISATION_A_Z.md)
- [**Didacticiel interactif**](http://127.0.0.1:5173/didacticiel.html) (teaser MP4 + chapitres voix) · prompt Minimax : [docs/PROMPT_VIDEO_DIDACTICIEL_MINIMAX.md](docs/PROMPT_VIDEO_DIDACTICIEL_MINIMAX.md)
- [**Document de solution** (démarche, livrés, reste)](docs/SOLUTION_FIELDPROOF.md)
- [**Positionnement** — traçabilité opérationnelle & preuves](docs/POSITIONNEMENT_FIELDPROOF_TRACABILITE.md)
- [**Backlog Phase 5 / agents M&E**](docs/PHASE5_BACKLOG_AGENTS_ME.md)
- [**Décisions stratégiques 1.0**](docs/DECISIONS_STRATEGIQUES_1.0.md)
- [**Vision 1.0** — pilotage intégré organisations](docs/VISION_FIELDPROOF_1.0.md)
- [**Audit écarts** 0.2 → 1.0](docs/AUDIT_ECARTS_0.2_vers_1.0.md)
- [**Démo gratuite (Render + Supabase)**](docs/DEPLOY_GRATUIT.md)
- [**Sécurité & déploiement**](docs/SECURITY_HARDENING.md)
- [ADR](docs/adr/README.md)
- [Modèle de données 1.0](docs/MODELE_DONNEES_1.0.md)
- [Matrice RBAC](docs/RBAC_MATRICE.md)
- [Cahier des charges](docs/CAHIER_DES_CHARGES.md)
- [Architecture M&E 0.2](docs/ARCHITECTURE.md)
- [Vision M&E (historique)](docs/VISION_APP_COMPLETE_ME.md)

## Contact du concepteur

- **Concepteur :** **YEBADOKPO Sidoine Kolaole** (MEAL Officer · Expert IA, Data Science & DevOps)
- **Email :** `syebadokpo@gmail.com`
- **LinkedIn :** https://www.linkedin.com/in/sidoineko
- **GitHub / Portfolio :** https://github.com/Sidoine1991

## Hors production

Prototype de développement. Avant un pilote ONG : auth JWT/RBAC, Alembic, stockage objet, chiffrement local, tests et gestion avancée des conflits.
