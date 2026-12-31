# Matrice RBAC FieldProof AI 1.0

**Supersedes :** bascule UI Terrain/Admin sans contrôle d’accès réel.  
**Liens :** VISION_FIELDPROOF_1.0.md, adr/README.md (ADR-0002).  
**User :** « Continu » — pack architecture Phase 0 suite analyse ChatGPT.

**Règle :** permission serveur + `organization_id` du token. L’UI ne fait que cacher.

## Rôles

`org_admin` · `director` · `se_coord` · `project_lead` · `finance` · `field_agent` · `partner` · `donor_readonly`

## Matrice (C/R/U/V)

| Ressource | admin | director | se_coord | project_lead | finance | field | donor |
|-----------|-------|----------|----------|--------------|---------|-------|-------|
| Users/rôles | CRU | R | — | — | — | — | — |
| Conventions/projets/PTBA | CRU | R | RU | RU | R | R* | R* |
| Indicateurs | CRU | R | CRUV | RU | R | R | R* |
| Activités | R | R | RU | RU | R | CRU* | — |
| Preuves (revue) | R | R | V | R | R | C | — |
| Budgets/dépenses/paiements | R | R | R | R | CRUV | — | R* |
| Rapports | R | V | CRUV | RU | R$ | — | R publiés |
| Imports | CRU | — | CRU | RU | RU | — | — |

\* périmètre assigné / publié uniquement. `$` = sections financières.

## Offline

Agent terrain : collecte limitée au périmètre téléchargé. Finance : pas de modification libre offline pour tous.

## Phase 1

JWT (`user_id`, `org_id`, `roles`) · `require_roles` FastAPI · filtre SQL tenant · login avant Admin.
