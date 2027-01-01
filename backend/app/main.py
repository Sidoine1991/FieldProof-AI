"""FieldProof AI — M&E API (architecture complète, seed démo séparé).

Caller: uvicorn. Hardened for prod: TrustedHost, security headers, docs off.
User: « fais les tet de securité et reparer notre solution au deploiemznt »
"""

import asyncio
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.config import assert_secure_runtime, settings
from app.db import init_db
from app.middleware_security import SecurityHeadersMiddleware
from app.routers import (
    admin,
    auth,
    catalog,
    fielddata,
    finance,
    frameworks,
    governance,
    health,
    intelligence,
    org_documents,
    orgintel,
    procurement,
    ptba,
    reports,
    sync,
)
from app.routers.auth import ensure_demo_admin, sync_demo_admin_password_if_needed

_is_prod = (settings.app_env or "").lower() == "prod"


def _run_boot_jobs() -> None:
    """Seed / admin après ouverture du port (évite Port scan timeout Render)."""
    init_db()
    env = (settings.app_env or "").lower()
    if settings.seed_demo_on_boot and env in ("demo", "dev"):
        from app.seed_demo import seed

        try:
            seed()
        except Exception as exc:  # noqa: BLE001 — boot démo ne doit pas tuer l'API
            print(f"WARNING: seed_demo failed (API continues): {exc}")
    if settings.bootstrap_demo_admin:
        try:
            ensure_demo_admin()
            sync_demo_admin_password_if_needed()
        except Exception as exc:  # noqa: BLE001
            print(f"WARNING: ensure_demo_admin failed: {exc}")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    assert_secure_runtime()
    # Bind $PORT tout de suite ; init DB/seed en tâche de fond.
    boot = asyncio.create_task(asyncio.to_thread(_run_boot_jobs))
    print(
        f"BOOT app_env={settings.app_env!r} port={os.environ.get('PORT')!r} "
        f"render={bool(os.environ.get('RENDER'))}"
    )
    try:
        yield
    finally:
        if not boot.done():
            boot.cancel()
            try:
                await boot
            except (asyncio.CancelledError, Exception):
                pass


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Plateforme M&E offline-first : conventions, cadre logique, PTBA, "
        "indicateurs, réalisations terrain + preuves, rapports."
    ),
    lifespan=lifespan,
    docs_url=None if _is_prod else "/docs",
    redoc_url=None if _is_prod else "/redoc",
    openapi_url=None if _is_prod else "/openapi.json",
)

# Order: TrustedHost (outer) → CORS → security headers
# Render injecte RENDER_EXTERNAL_HOSTNAME ; sans ça → "Invalid host header".
_hosts = [h.strip() for h in settings.trusted_hosts.split(",") if h.strip()]
_render_host = (os.environ.get("RENDER_EXTERNAL_HOSTNAME") or "").strip()
if _render_host and _render_host not in _hosts:
    _hosts.append(_render_host)
_env = (settings.app_env or "").lower()
if _env == "demo" or os.environ.get("RENDER"):
    for extra in (".onrender.com", "localhost", "127.0.0.1"):
        if extra not in _hosts:
            _hosts.append(extra)
# Sur Render, le Host public doit passer même si TRUSTED_HOSTS a été oublié.
if _env == "demo" or (_render_host and os.environ.get("RENDER")):
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["*"])
elif _hosts:
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=_hosts)

def _parse_cors_origins(raw: str) -> list[str]:
    out: list[str] = []
    for part in raw.split(","):
        o = part.strip()
        if not o or "REMPLACER" in o.upper() or "*" in o:
            continue
        if o not in out:
            out.append(o)
    return out


_cors_origins = _parse_cors_origins(settings.cors_origins)
# Démo / Render : Vite local + tout Static Site *.onrender.com
_demo_like = _env == "demo" or bool(os.environ.get("RENDER"))
if _demo_like:
    for o in (
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ):
        if o not in _cors_origins:
            _cors_origins.append(o)
_cors_regex = r"https://.*\.onrender\.com" if _demo_like else None
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_origin_regex=_cors_regex,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
)
app.add_middleware(SecurityHeadersMiddleware)


@app.get("/")
def root() -> dict:
    """Évite un 404 nu sur l’URL publique Render (c’est l’API, pas le front)."""
    return {
        "service": "fieldproof-api",
        "status": "ok",
        "health": "/health",
        "login": "POST /api/v1/auth/login",
        "hint": "Déployer le Static Site frontend ; cette URL est uniquement l’API.",
    }


app.include_router(health.router)
app.include_router(auth.router, prefix="/api/v1/auth")
app.include_router(catalog.router, prefix="/api/v1")
app.include_router(frameworks.router, prefix="/api/v1")
app.include_router(ptba.router, prefix="/api/v1")
app.include_router(finance.router, prefix="/api/v1")
app.include_router(fielddata.router, prefix="/api/v1")
app.include_router(intelligence.router, prefix="/api/v1")
app.include_router(orgintel.router, prefix="/api/v1")
app.include_router(sync.router, prefix="/api/v1")
app.include_router(reports.router, prefix="/api/v1")
app.include_router(org_documents.router, prefix="/api/v1")
app.include_router(procurement.router, prefix="/api/v1")
app.include_router(governance.router, prefix="/api/v1")
app.include_router(admin.router, prefix="/api/v1/admin")
