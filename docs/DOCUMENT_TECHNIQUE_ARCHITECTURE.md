# FieldProof AI — Document Technique & Architectural

**Version :** 1.0 RC (Démo publique active)  
**Auteur & Concepteur :** **YEBADOKPO Sidoine Kolaole** — MEAL Officer, Expert IA, Data Science & DevOps  
**Dépôt officiel :** https://github.com/Sidoine1991/FieldProof-AI  
**Application (Démo publique) :** https://fieldproof-web-e9qs.onrender.com  

---

## 1. Résumé exécutif

**FieldProof AI** est une plateforme intégrée de **Gestion Axée sur les Résultats (GAR)**, de **Suivi-Évaluation (S&E)**, de **Passation de Marchés (PPM & ANO)** et de **Traçabilité opérationnelle** conçue pour relier l'ensemble des acteurs d'un programme de développement :

1. **Niveau local (toutes filières)** : coopératives agricoles (cacao, anacarde, riz, maïs, maraîchage, élevage…), groupements de producteurs, associations et équipes de terrain opérant souvent en zone blanche.
2. **Niveau national** : ONG, Unités de Gestion de Projets (UGP), ministères techniques, agences d'exécution et fonds nationaux.
3. **Niveau international** : bailleurs de fonds, agences de coopération et auditeurs indépendants exigeant des preuves vérifiables, une exécution budgétaire transparente et une gouvernance irréprochable.

> **Promesse centrale :** *Chaque engagement doit pouvoir être suivi ; chaque réalisation documentée ; chaque preuve examinée ; chaque marché tracé ; chaque résultat expliqué.*

---

## 2. Contexte, problématique et justification

### 2.1 Constat opérationnel sur le terrain

Dans les projets et programmes de développement (nationaux comme internationaux), la chaîne d'information est généralement fragmentée :
- Les activités de terrain sont saisies sur papier ou dans des formulaires isolés, sans lien natif avec le **PTBA** (Plan de Travail et Budget Annuel) ni avec le **cadre logique**.
- Les pièces justificatives (photos, listes de présence, procès-verbaux) circulent dans des messageries ou dossiers locaux non scellés, rendant la vérification longue et exposée aux doublons.
- Le suivi financier (prévu → engagé → payé) et la **passation de marchés** (demandes de cotation, appels d'offres, demandes de propositions, Avis de Non-Objection) vivent dans des tableurs séparés, coupés de l'avancement physique réel.
- Lors des audits ou revues à mi-parcours, la reconstitution de la piste d'audit entre *« ce qui était prévu »*, *« ce qui a été payé »* et *« ce qui a été réellement livré sur le terrain »* mobilise des semaines de travail.

### 2.2 Fondements méthodologiques et sources de référence

L'architecture de FieldProof AI s'appuie directement sur les standards internationaux suivants :

| Référentiel / Source | Apport dans FieldProof AI | Lien officiel |
|---|---|---|
| **OCDE — CAD : Gestion Axée sur les Résultats (GAR) & Critères d'évaluation révisés** | Structuration hiérarchique *Convention → Cadre logique → Indicateurs (baseline, cibles, réalisations) → PTBA → Activités*, permettant d'évaluer pertinence, cohérence, efficacité et efficience. | https://www.oecd.org/en/topics/results-based-management.html |
| **IATI — International Aid Transparency Initiative** | Standardisation de la traçabilité entre financements, conventions, organisations d'exécution, zones géographiques et résultats publiés. | https://iatistandard.org/ |
| **PNUD — Cadre d'assurance qualité des données de suivi** | Contrôle des sources, traçabilité des calculs d'indicateurs (`manual` vs `computed`), détection des anomalies et des pièces manquantes. | https://www.undp.org/ |
| **OCDE — Principes sur l'Intelligence Artificielle (révision 2024)** | Posture stricte d'**IA assistive et explicable** : les assistants IA citent leurs sources, indiquent leurs limites et leur indice de confiance, mais **ne valident jamais** une preuve ou un rapport à la place d'un humain. | https://oecd.ai/en/ai-principles |
| **Directives Passation de Marchés (Banque mondiale, AFD, BAD, UE, codes UEMOA/CEMAC)** | Intégration du Plan de Passation de Marchés (PPM) couvrant `DC`, `CF`, `AOR`, `AOO`, `AMI`, `DP` et `GG` (entente directe justifiée), avec suivi des **Avis de Non-Objection (ANO)** bailleurs. | https://www.worldbank.org/en/projects-operations/products-and-services/brief/procurement-policies-and-procedures |
| **OWASP API Security & ASVS / Principes RGPD** | Durcissement JWT (`iss`, `aud`, `exp`), isolation multi-tenant stricte, en-têtes HTTP de sécurité, rate-limiting, chiffrement des clés LLM (BYOK) et journal d'audit immuable exportable. | https://owasp.org/www-project-api-security/ |

### 2.3 Pourquoi adopter FieldProof AI ?

- **Zéro rupture en zone blanche :** les coopératives et animateurs collectent hors ligne (IndexedDB / PWA) et synchronisent de manière idempotente dès le retour du réseau.
- **Preuve infalsifiable après collecte :** chaque photo ou justificatif est scellé par une empreinte cryptographique **SHA-256** et horodaté, avec détection automatique des doublons suspects.
- **Continuum budgétaire et marchés :** rapprochement natif entre PTBA, budget analytique (*prévu → engagé → payé*) et passation de marchés (*PPM & ANO*).
- **Confiance des bailleurs et auditeurs :** matrice **RBAC**, posture de sécurité vérifiable en temps réel et **journal d'audit CSV** exportable en un clic.

---

## 3. Architecture technique détaillée

### 3.1 Vue d'ensemble (Couches logicielles)

```
┌──────────────────────────────────────────────────────────────────────────┐
│                 CLIENT WEB / PWA OFFLINE-FIRST (React + TS)              │
│  • AppShell (Sidebar groupée + Palette Ctrl+K + Responsive mobile)       │
│  • Espace Terrain : Collecte offline (Dexie/IndexedDB), GPS, SHA-256     │
│  • Espace Admin HQ : Dashboard, Revue preuves, Budget, PPM/ANO, Audit    │
└───────────────────────────────┬──────────────────────────────────────────┘
                                │ HTTPS / REST JSON + Bearer JWT
                                ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                    API BACKEND FASTAPI (Python 3.12+)                    │
│  • Middlewares : TrustedHost → CORS explicite → SecurityHeaders (OWASP)  │
│  • Auth & RBAC : JWT HS256 (iss/aud/exp), bcrypt, rate-limit login       │
│  • Routeurs métier isolés par organization_id :                          │
│    catalog · frameworks · ptba · sync · finance · procurement ·          │
│    fielddata · orgintel · intelligence · governance · admin · reports    │
│  • Services : audit.py (journal immuable), indicators_compute,           │
│    deliverable_checklist, alerts_engine, report_ai, llm_client (BYOK)    │
└───────────────────────────────┬──────────────────────────────────────────┘
                                │ SQLAlchemy 2.0 (DDL portable)
                                ▼
┌──────────────────────────────────────────────────────────────────────────┐
│             BASE DE DONNÉES & STOCKAGE (SQLite / PostgreSQL)             │
│  • PostgreSQL (Supabase / Render) en production · SQLite WAL en local    │
│  • Stockage pièces justificatives par organisation + hash SHA-256        │
└──────────────────────────────────────────────────────────────────────────┘
```

### 3.2 Stack technologique

- **Frontend :** React 18, TypeScript 5.7, Vite 6, `vite-plugin-pwa` (Workbox), Dexie 4 (IndexedDB offline).
- **Backend :** FastAPI 0.170+, Starlette 1.11+, Uvicorn, SQLAlchemy 2.0, Psycopg 3, Pydantic Settings, PyJWT 2.15+, bcrypt, Cryptography 51+.
- **Déploiement :** Docker (`--workers 1` pour SQLite, multi-instance possible sous PostgreSQL), Blueprint `render.yaml` (API Docker + Static Site CDN + PostgreSQL managé).

### 3.3 Modèle de données et traçabilité

Les entités principales sont cloisonnées par `organization_id` :
- **Référentiel & GAR :** `organizations`, `org_units`, `donors`, `conventions`, `projects`, `results_frameworks`, `rf_nodes`, `indicators`, `indicator_targets`, `indicator_values`, `ptbas`, `ptba_nodes`.
- **Collecte & Preuves :** `activity_realizations`, `evidences` (avec `content_sha256`, `duplicate_of`, `review_status`), `sync_receipts` (garantissant l'idempotence via `operation_id`), `beneficiaries`, `attendance`, `form_templates`, `form_submissions`.
- **Finances & Marchés :** `budgets`, `budget_versions`, `budget_lines`, `commitments`, `expenses`, `payments`, `procurement_items` (catégorie, méthode `AOO/AOR/AMI/DP/CF/DC/GG`, montants estimé/attribué, `donor_ano_required`, `donor_ano_status`, statut marché, référence manuel).
- **Gouvernance, Reporting & IA :** `reports`, `report_approvals`, `donor_deliverables`, `deliverable_requirements`, `community_feedback`, `alerts`, `audit_events`, `ai_runs`, `user_llm_keys` (chiffrées au repos).

---

## 4. Sécurité, confidentialité et gouvernance

| Contrôle | Implémentation |
|---|---|
| **Isolation multi-tenant** | Chaque requête authentifiée extrait `organization_id` du JWT vérifié côté serveur ; aucune requête client ne peut accéder aux données d'une autre organisation. |
| **Durcissement JWT & mots de passe** | Signatures HS256 avec `iss`, `aud` et `exp` obligatoires ; hachage `bcrypt` ; limitation des tentatives sur `/api/v1/auth/login`. |
| **En-têtes HTTP & production** | `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Permissions-Policy`, `HSTS` et désactivation OpenAPI en `APP_ENV=prod`. |
| **Intégrité des preuves** | Empreinte `SHA-256` calculée dès la capture et vérifiée lors de la synchronisation ; détection de doublons et revue humaine obligatoire (`collected → synced → validated`). |
| **Journal d'audit immuable** | Service `audit.py` traçant créations, revues de preuves, transitions de rapports, opérations PPM/ANO et exports CSV dans `audit_events` (exportable via `/api/v1/governance/audit-log/export`). |
| **Confidentialité & IA (BYOK)** | Clés API LLM personnelles chiffrées au repos ; aucune donnée d'organisation n'est revendue ni utilisée pour réentraîner des modèles tiers. |

---

## 5. Statut de démonstration & retours partenaires

FieldProof AI est actuellement déployé en **version de démonstration publique** afin de permettre aux coopératives, ONG, UGP et partenaires techniques/financiers de tester l'ensemble du parcours (collecte offline, revue S&E, budget, passation de marchés PPM/ANO, assistants IA et journal d'audit) et de formuler leurs retours avant mise en production dédiée.

- **Application en ligne (Démo) :** https://fieldproof-web-e9qs.onrender.com  
- **Compte démo (sans données réelles) :** `admin@demo.fieldproof.local` / `demo-admin-change-me`  
- **Didacticiel interactif intégré :** `/didacticiel.html`

---

## 6. Contact du concepteur & partenariats

Pour toute demande de démonstration personnalisée, d'audit technique, de déploiement pilote ou de partenariat institutionnel :

- **Concepteur :** **YEBADOKPO Sidoine Kolaole**
- **Profil :** MEAL Officer (depuis 2020) · Expert IA, Data Science & DevOps
- **Localisation :** Bohicon, République du Bénin
- **Email :** `syebadokpo@gmail.com`
- **LinkedIn :** https://www.linkedin.com/in/sidoineko
- **GitHub (Code & Portfolio Projets) :** https://github.com/Sidoine1991
- **Dépôt FieldProof AI :** https://github.com/Sidoine1991/FieldProof-AI
