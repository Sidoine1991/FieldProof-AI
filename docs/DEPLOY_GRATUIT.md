# Démo FieldProof AI — 0 € (recruteurs & testeurs)

Remplace / complète les URLs locales du README pour une **démo publique gratuite**.  
Lié depuis : README.md.  
User : « je ne veux pas depenser d'argen… recruteur… tester toutes les fonctionnalités »

Objectif : faire tester Terrain, Admin, preuves, budget, assistants **sans payer**.

## Architecture gratuite

| Pièce | Service free | Rôle |
|-------|----------------|------|
| API FastAPI | **Render** (Web Service free) | Backend + JWT |
| Postgres | **Supabase** (free) | Données persistantes |
| Front React | **Render Static** ou **Cloudflare Pages** | UI + didacticiel + teaser |
| Preuves photos | Disque Render (éphémère) | Suffisant pour une démo |

Limites free :
- Cold start Render ~30–60 s après inactivité.
- Photos peuvent être perdues au redéploiement ; le reste reste en Postgres.

---

## 1. Supabase (gratuit)

1. Projet sur [supabase.com](https://supabase.com).  
2. Settings → Database → URI Postgres.  
3. Pour FieldProof :  
   `postgresql+psycopg://postgres:MOTDEPASSE@db.XXXX.supabase.co:5432/postgres`

---

## 2. Render — API Docker (gratuit)

Blueprint (`render.yaml`) ou Web Service manuel :

- Runtime **Docker**, plan **Free**, health `/health`

Variables :

| Variable | Valeur |
|----------|--------|
| `APP_ENV` | `demo` |
| `BOOTSTRAP_DEMO_ADMIN` | `true` |
| `SEED_DEMO_ON_BOOT` | `true` |
| `JWT_SECRET` | ≥ 32 caractères |
| `DEMO_ADMIN_EMAIL` | `admin@demo.fieldproof.local` |
| `DEMO_ADMIN_PASSWORD` | **autre** que `demo-admin-change-me` |
| `DATABASE_URL` | URI Supabase ci-dessus |
| `CORS_ORIGINS` | `http://localhost:5173` (+ URL front si hors `*.onrender.com`) |
| `TRUSTED_HOSTS` | `.onrender.com` (sinon page « Invalid host header ») |
| `STORAGE_ROOT` | `/app/storage` |

Au 1er boot : admin démo + jeu IFRIZ.

Si les logs montrent `Exited with status 128` ou `Port scan timeout` :
1. Settings → **clear any custom Start Command** (garder le Dockerfile `CMD`)
2. Manual Deploy → **Clear build cache & deploy**
3. Vérifier `APP_ENV=demo` et `DATABASE_URL` (pooler Supabase)

---

## 3. Front statique (gratuit)

```powershell
cd frontend
copy .env.production.example .env.production
# VITE_API_BASE_URL=https://VOTRE-API.onrender.com
npm ci
npm run build
```

Publier `frontend/dist/` sur Render Static Site ou Cloudflare Pages  
(build : `npm ci && npm run build`, publish : `dist`).

---

## 4. Accès recruteur

```
URL     : https://… (front)
Email   : admin@demo.fieldproof.local
Mot de passe : (DEMO_ADMIN_PASSWORD)
```

Test : login → Terrain (activité + photo + sync) → Admin (revue, indicateurs,
budget, rapport, assistant). Didacticiel : `/didacticiel.html`.

Astuce cold start : ouvrir d’abord `https://API/health`, attendre ~1 min.

---

## Ce qu’on évite pour rester à 0 €

Disque persistant Render, Postgres Render payant, multi-workers.

Plus tard (budget) : `APP_ENV=prod`, pas de bootstrap, stockage objet.
