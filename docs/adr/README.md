# Architecture Decision Records (FieldProof AI 1.0)

**Supersedes :** décisions implicites du MVP 0.2 non formalisées.  
**Liens :** [VISION_FIELDPROOF_1.0.md](../VISION_FIELDPROOF_1.0.md), [AUDIT_ECARTS_0.2_vers_1.0.md](../AUDIT_ECARTS_0.2_vers_1.0.md), README.  
**User :** « Continu » — prise en compte analyse ChatGPT (pilotage intégré).

## ADR-0001 — Monolithe modulaire

- **Status :** Accepted (2026-12-30)
- **Decision :** FastAPI monolithe modulaire (routers/services par domaine), pas de microservices au démarrage.
- **Why :** Simplicité pilote ; frontières claires pour extraction ultérieure.

## ADR-0002 — SaaS multi-tenant

- **Status :** Accepted
- **Decision :** Isolation par `organization_id` + contrôles serveur ; RLS Postgres plus tard.
- **Why :** Plusieurs ONG ; interdit `ORG_ID` hardcodé côté client.

## ADR-0003 — PostgreSQL référence

- **Status :** Accepted
- **Decision :** PostgreSQL (+ PostGIS) = DB référence 1.0 + Alembic ; SQLite = dev/tests.
- **Why :** Multi-tenant, géospatial, concurrence.

## ADR-0004 — Finance analytique (pas ERP)

- **Status :** Accepted
- **Decision :** Cycle prévu / révisé / engagé / liquidé / payé ; multi-devise (montant d’origine conservé) ; imports comptables ; pas de partie double v1.
- **Why :** Relier budget ↔ activités ↔ résultats sans remplacer la compta.

## ADR-0005 — IA responsable

- **Status :** Accepted
- **Decision :** Assistants métier avec sources/limites/confiance ; jamais auto-validation preuve, dépense ou décision.
- **Why :** Différenciateur sans perdre la confiance audit/bailleur.

## Suite Phase 0

- [x] `docs/MODELE_DONNEES_1.0.md`
- [x] `docs/RBAC_MATRICE.md`
