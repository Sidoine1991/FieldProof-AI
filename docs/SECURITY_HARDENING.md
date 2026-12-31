# FieldProof AI — sécurité & déploiement

Rapport opérationnel suite aux correctifs (JWT, headers, rate-limit login, image Docker single-worker).

User: « fais les tet de securité et reparer notre solution au deploiemznt »

## Recherche (baseline OWASP / FastAPI)

| Contrôle | Statut | Où |
|---|---|---|
| JWT `iss` / `aud` + `require` | OK | `app/security.py` |
| Secrets par défaut refusés en `prod` | OK | `app/config.py` → `assert_secure_runtime` |
| Headers `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy` (+ HSTS en prod) | OK | `app/middleware_security.py` |
| Rate-limit login (fenêtre 60 s) | OK | `check_login_rate_limit` + `auth.py` |
| TrustedHost + CORS explicite (pas `*`) | OK | `app/main.py` |
| Docs OpenAPI désactivées en prod | OK | `app/main.py` (`docs_url=None`) |
| Uvicorn **1 worker** (SQLite + rate-limit mémoire) | OK | `Dockerfile` `CMD --workers 1` |
| Compte démo auto en prod | Bloqué | `BOOTSTRAP_DEMO_ADMIN=false` requis |

## Tests

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pytest -q tests/test_security.py tests/test_auth.py
```

Couverture `test_security.py` : headers, JWT iss/aud, rejet token sans claims, rate-limit, garde-fous prod.

## Déploiement Docker (API)

1. Copier `backend/.env.example` → variables d’environnement compose.
2. Renseigner au minimum :
   - `APP_ENV=prod`
   - `JWT_SECRET` (≥ 32 caractères, unique)
   - `DEMO_ADMIN_PASSWORD` ≠ défaut (ou désactiver bootstrap)
   - `BOOTSTRAP_DEMO_ADMIN=false`
   - `CORS_ORIGINS` = origines front exactes
   - `TRUSTED_HOSTS` = FQDN / IP du service
3. Lancer :

```powershell
docker compose up -d --build
```

- API : `http://127.0.0.1:8000/health`
- DB (optionnel) : service `db` Postgres 16
- **Ne pas** scaler l’API multi-replicas avec SQLite ; passer Postgres (`DATABASE_URL`) avant.

## Restant (hors MVP)

- WAF / reverse-proxy TLS (Caddy/nginx) devant l’API
- Rate-limit distribué (Redis) si multi-instance
- Rotation JWT + refresh tokens
- Scan dépendances CI (`pip-audit` / `npm audit`)
