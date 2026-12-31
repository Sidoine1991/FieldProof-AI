# Audit FieldProof AI 0.2 → Vision 1.0

**Supersedes :** rien (premier audit écarts formalisé).  
**Liens :** [VISION_FIELDPROOF_1.0.md](VISION_FIELDPROOF_1.0.md), [SOLUTION_FIELDPROOF.md](SOLUTION_FIELDPROOF.md), README.  
**User :** « Continu » — intégrer les développements ChatGPT (vision pilotage + audit frontend/backend).

**Date :** 30 décembre 2026  
**Périmètre :** dépôt local réel  
**Décision :** conserver React/Dexie/FastAPI/sync UUID/preuves ; renforcer ; construire finance, auth, multi-tenant, object storage.

---

## 1. Backend réel

Présent : `config`, `db` (DDL), `schemas`, `main`, routers (`health`, `catalog`, `frameworks`, `ptba`, `sync`, `reports`, `admin`), `report_ai`, `seed_demo`.

**Absent :** tables finance détaillées, users/roles, audit_log, Alembic, JWT/tenant middleware, object storage.

Tables actuelles : organizations → … → conventions, projects, frameworks, indicators, ptbas, activity_realizations, evidences, sync_receipts, reports.  
Finance = `ptbas.total_budget` + `ptba_nodes.amount` seulement.

---

## 2. Frontend réel

Présent : Terrain/Admin, collecte offline, sync, admin dashboard/imports/revue/indicateurs/rapports+IA.

**Absent :** auth client, module finance UI, portail partenaires, gestion users.

---

## 3. Écarts critiques

| Prio | Constat code | Action 1.0 |
|------|--------------|------------|
| P0 | `ORG_ID` hardcodé | Contexte org via auth |
| P0 | Pas d’auth / Bearer | JWT + vérif serveur |
| P0 | Admin = bouton UI | RBAC réel |
| P1 | Preuves Base64 JSON | Blob + object storage |
| P1 | `DEVICE_ID` fixe | UUID installation |
| P1 | Sync sans lock/backoff | File + retry |
| P1 | Activité/preuve non atomiques Dexie | Transaction locale |
| P1 | `ptba_node_id` optionnel | Liaison obligatoire |
| P1 | Pas de domaine financier | Construire domaine D |
| P2 | IA = reporting heuristique | Étendre après données fiables |
| P2 | Pas de feedback communautaire | Domaine J plus tard |

---

## 4. Conserver / renforcer / construire

| Domaine | Décision |
|---------|----------|
| A Gouvernance | Construire (RBAC, multi-tenant) |
| B Conventions | Renforcer |
| C Planification | Renforcer |
| D Finance | **Construire** |
| E Terrain | Conserver + renforcer |
| F Indicateurs | Renforcer (calcul auto) |
| G Preuves | Conserver + object storage |
| H Reporting | Renforcer (workflows) |
| I IA | Faire évoluer |
| J Feedback | Plus tard |

Stack : React/TS/Dexie/FastAPI/SHA-256 **conserver** ; Postgres **référence** ; SQLite **dev** ; Alembic/auth/CI **priorité**.

---

## 5. Migration (sans big-bang)

1. Geler 0.2 comme référence démo.  
2. Finir Phase 0 docs (ADR, modèle finance, RBAC).  
3. Postgres + Alembic.  
4. Auth + contexte organisation **avant** nouveaux écrans sensibles.  
5. Object storage pour nouvelles preuves.  
6. Module finance branché sur projets/PTBA.  
7. Sync offline renforcée.  
8. IA décisionnelle ensuite.

---

## 6. Prochaines actions

1. ADR structurants (`docs/adr/`).  
2. `MODELE_DONNEES_1.0.md` (finance + liens).  
3. `RBAC_MATRICE.md`.  
4. Phase 1 code (auth, Alembic) sans casser Terrain/Admin démo.  
5. Données réelles = environnement démo dédié uniquement.

---

*Audit code local 30/12/2026 — à actualiser par phase.*
