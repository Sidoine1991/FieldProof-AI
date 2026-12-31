# Phase 5 — backlog aligné agents M&E (post-revue 0.8)

**Supersedes :** vague « reste Phase 5 » générique dans SOLUTION §5.5.  
**Lié depuis :** SOLUTION_FIELDPROOF.md, DECISIONS_STRATEGIQUES_1.0.md, README.  
**User :** « Continu » / « continu » — terminer plan Agents IA perfectionnement.

**Date :** 31 décembre 2026  
**Entrées :** revue Cursor (fastapi / react / db / silent-failure) · Claude CLI en secours · décisions figées  
**Hors scope :** ERP, LLM SaaS sans décision écrite, données org réelles.

---

## Audit assistants FieldProof (état)

| Clé | Rôle actuel | Limites | Alignement marché |
|-----|-------------|---------|-------------------|
| `project_analyst` | Synthèse activités / budget | Heuristique counts | Zoriva Portfolio Copilot (partiel) |
| `reporting_assistant` | Aide brouillon rapport | Pas de template bailleur | ReportsAI / Pendo (écart) |
| `risk_detection` | Écarts / alertes | Pas de mitigation structurée | Zoriva Risk agent (socle) |
| `data_quality` | Preuves pending / sync | Pas d’outliers terrain | Zoriva Data Quality (écart) |
| `recommendation_engine` | Actions suggérées | Pas de boucle validation UI dédiée | Doctrine HITL OK |

Doctrine inchangée : **sources + période + limites + confiance &lt; 1 + `ai_runs`** ; jamais d’auto-validation preuve/dépense.

---

## Backlog priorisé (pilote ONG)

### P0 produit — **fait (0.9)**
1. **Pièces manquantes ↔ livrables** — table `deliverable_requirements` · `GET …/checklist` · Admin Pilotage.
2. **Data Quality Agent+** — anomalies sync + alertes `data_quality` / `donor_compliance`.
3. **Postgres path (socle)** — `NUMERIC(18,2)` money dans SCHEMA · index unique `uq_budget_versions_one_current` · Alembic `0006_phase5_p0` (ALTER Postgres). Baseline Alembic complète = reste.

### P1 produit
4. **Reporting Agent + citations — fait** — `report_ai` v2 (`citations[]`, markers `[E*]/[I*]/[A*]`) · `reporting_assistant` renvoie brouillon + refs · Admin Rapports affiche sources · canevas IFRIZ/PADAAM (`fixtures/ifriz_padaam_2026_canevas.json`) + import PTBA `nodes[]`.
5. Prévision indicateur « on track / shortfall » (inspiration eSuivi) — calculatoire, pas LLM.
6. Feedback communautaire : réponse + statut depuis Terrain (boucle fermée).
7. Cookie httpOnly / BFF pour JWT (sortie localStorage en prod).

### P2 industrialisation
8. Capacitor Android · backups · multi-org picker si plusieurs memberships.
9. LLM optionnel derrière feature flag + mêmes garde-fous `ai_runs`.

---

## Correctifs techniques déjà appliqués (vague 1 → P0)

- Sync **JWT obligatoire** + scope org ; preuves liées activité **même org** ; dédup SHA **par org**.
- Orgintel : FK projet/convention validés ; UPDATE avec `organization_id` ; org manquante → 404.
- Config : `APP_ENV` + refus secrets défaut hors `dev`/`test`.
- Tests : `rebind_engine` + suite **21/21**.
- Frontend : disclaimer typed ; `aria-selected` tabs Admin ; sync preuves non silencieuse ; API 401 → `clearSession`.
