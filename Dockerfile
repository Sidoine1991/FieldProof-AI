# FieldProof AI API — single-worker image (SQLite-safe; no multi-worker race).
# Called by: docker-compose.yml service `api`. No prior Dockerfile in repo.
# User: « fais les tet de securité et reparer notre solution au deploiemznt »
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_ENV=prod \
    BOOTSTRAP_DEMO_ADMIN=false

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
      curl \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY backend/app /app/app
COPY backend/fixtures /app/fixtures
# Served by org_documents + seed preuves pack (Render image).
COPY docs/demo_paix_du_monde /app/docs/demo_paix_du_monde

RUN mkdir -p /app/storage /app/data \
    && useradd --create-home --uid 10001 appuser \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

# Render injecte $PORT ; en local on garde 8000.
ENV PORT=8000

# Pas de HEALTHCHECK Docker : Render sonde $PORT lui-même (évite faux Port scan timeout).

# Single worker: SQLite / rate-limit mémoire / lifespan ne sont pas multi-process safe.
CMD ["sh", "-c", "echo BINDING_PORT=${PORT:-8000} && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]
