# FieldProof AI 1.0 — Vision produit & architecture cible

**Supersedes :** orientation « M&E + preuves seule » de [VISION_APP_COMPLETE_ME.md](VISION_APP_COMPLETE_ME.md) (conservée comme historique M&E).  
**Liens :** README.md, [SOLUTION_FIELDPROOF.md](SOLUTION_FIELDPROOF.md), [POSITIONNEMENT_FIELDPROOF_TRACABILITE.md](POSITIONNEMENT_FIELDPROOF_TRACABILITE.md), [AUDIT_ECARTS_0.2_vers_1.0.md](AUDIT_ECARTS_0.2_vers_1.0.md).  
**User :** « Continu » — images + repositionnement traçabilité / preuves / pilotage intégré.

**Date :** 30 décembre 2026  
**Statut :** Orientation stratégique (figer avant refonte code majeure)  
**Principe :** conserver le socle v0.2 ; ne pas repartir de zéro ; ne pas devenir un ERP généraliste.

---

## 1. Positionnement

### Ancien centre de gravité (v0.2)

Plateforme M&E + preuves offline-first (collecter, synchroniser, vérifier, rapporter).

### Nouveau centre de gravité (v1.0)

**FieldProof AI — The Intelligent Operating System for Development Organizations**  
Système intelligent de **pilotage** des organisations de développement.

**Promesse :**  
De la convention au résultat, du budget à la dépense, du terrain à la direction : une seule plateforme pour planifier, exécuter, contrôler, apprendre et décider.

### Huit questions produit

1. Quels projets et financements avons-nous ?  
2. Qu’avons-nous prévu ?  
3. Qu’avons-nous réalisé ?  
4. Combien avons-nous dépensé / taux d’exécution budgétaire ?  
5. Quelles réalisations sont documentées et vérifiées ?  
6. Quels résultats obtenons-nous ?  
7. Quels risques compromettent nos engagements ?  
8. Quelles décisions prendre maintenant ?

### Marché (orientation ChatGPT validée côté produit)

ONG nationales / internationales, associations, consortiums, programmes bailleurs — **régional Afrique de l’Ouest**, multi-pays, multi-devises, multi-bailleurs.

### Hors scope immédiat

Comptabilité générale, paie, RH avancée, achats/stocks complets, blockchain. FieldProof = couche analytique planification ↔ opérations ↔ finances de projet ↔ résultats.

---

## 2. Six piliers

Planifier · Exécuter · Documenter · Contrôler · Rendre compte · Décider.

---

## 3. Dix domaines fonctionnels

| Code | Domaine | Priorité | État v0.2 |
|------|---------|----------|-----------|
| A | Administration & gouvernance (RBAC, multi-tenant) | Critique | Esquisse orgs — **pas** auth |
| B | Financements & conventions | Haute | Partiel |
| C | Planification (cadre, PTBA) | Haute | Partiel |
| D | Finance analytique (prévu→engagé→payé) | Haute | **Absent** |
| E | Opérations terrain | Socle | Fort (offline/sync) |
| F | S&E & impact | Haute | Partiel |
| G | Preuves & conformité | Socle | Fort (hash/revue) |
| H | Reporting | Haute | Partiel + IA heuristique |
| I | IA décisionnelle | Différenciateur | Esquisse `report_ai` |
| J | Feedback communautaire | Différenciateur | Absent |

### Chaîne métier cible

```
CONVENTION → PLANIFICATION ↔ BUDGET → EXÉCUTION → PREUVES → RÉSULTATS → REPORTING → INTELLIGENCE
```

Sans preuve validée → pas de réalisé certifié. L’IA propose ; elle ne valide pas.

---

## 4. Cinq fonctions IA cibles

AI Project Analyst · AI Reporting Assistant · AI Risk Detection · AI Data Quality Assistant · AI Recommendation Engine  

Toute réponse : sources, période, limites, confiance. Jamais un fait absolu.

---

## 5. Architecture technique cible

| Décision | Recommandation |
|----------|----------------|
| Backend | Monolithe modulaire FastAPI |
| SaaS | Multi-tenant (`organization_id` + contrôles serveur) |
| DB | PostgreSQL + PostGIS (référence) ; SQLite = dev |
| Migrations | Alembic |
| Fichiers | Object storage (pas Base64 JSON prod) |
| Auth | JWT / OIDC + RBAC |
| Mobile | Capacitor + React |
| Offline | Dexie + UUID ops (renforcer) |
| IA | Couche d’abstraction + audit |

---

## 6. Roadmap

| Phase | Contenu |
|-------|---------|
| 0 | Pack architecture + audit (ce lot) |
| 1 | Postgres, Alembic, auth, RBAC, audit, object storage, CI |
| 2 | Conventions enrichies + PTBA lié + cycle financier |
| 3 | Terrain étendu + indicateurs auto + sync renforcée |
| 4 | Reporting workflows + alertes + IA documentée |
| 5 | Pilote régional + Android + industrialisation |

---

## 7. Pack livrables Phase 0

1. Ce document — vision 1.0  
2. [AUDIT_ECARTS_0.2_vers_1.0.md](AUDIT_ECARTS_0.2_vers_1.0.md)  
3. ADR dans `docs/adr/`  
4. Modèle données 1.0 (finance) — suivant  
5. Matrice RBAC — suivant  

---

*Ne pas lancer la refonte finance/multi-tenant sans modèle données + RBAC figés.*
