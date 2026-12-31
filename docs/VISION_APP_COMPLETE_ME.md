# FieldProof AI — Vision d'application M&E complète

**Références :** LogAlto (logframe, indicateurs, formulaires, analytics, reporting) · contexte Bénin (CCR-B, IFRIZ-B, PADAAM, FIPA/Rikolto, CIP-RIZ-AO, ATDA, PTBA, cadres logiques annotés)

**Principe :** FieldProof n’est pas seulement une app de preuves GPS/photos. C’est une plateforme M&E organisationnelle qui **alimente automatiquement** le cadre de résultats, le PTBA, les rapports d’activités / annuels et les évaluations — tout en gardant l’avantage différenciant : **preuves vérifiables offline-first**.

---

## 1. Problème réel (vu dans vos dossiers D:)

Une organisation type (IFRIZ-B, CCR-B) gère en parallèle :

| Artefact | Exemple local | Aujourd’hui souvent dans… |
|----------|---------------|---------------------------|
| Convention / subside | PADAAM, FIPA–Rikolto | PDF signés |
| Cadre logique + barème | `OK_IFRIZ_Suivi des indicateurs du cadre logique` | Excel annoté |
| PTBA | `Projet_PTBA_2026_IFRIZ-Benin.xlsx` | Excel (OS → R → Action → Activité) |
| Collecte terrain | Kobo / XLSForm PADAAM, FIPA contrats | Kobo / Excel |
| Preuves | Photos annexes rapport convention | WhatsApp / PUB / dossiers |
| Rapport opérationnel | Rapport global convention IFRIZ–PADAAM | Word |
| Évaluation / renouvellement | Note ≥14/20 → renouvellement | Grilles Excel |

**Rupture :** les activités terrain ne “remplissent” pas automatiquement le cadre logique ni le PTBA. Les rapports sont recompilés à la main. Les preuves ne sont pas liées aux indicateurs ni aux activités budgétisées.

---

## 2. Ce que fait LogAlto (référence à couvrir)

Modules essentiels à reproduire / dépasser :

1. **Portfolio projets** (multi-projets, multi-unités)
2. **Logframe / cadre de résultats** (niveaux configurables, vocabulaire libre)
3. **Indicateurs** (quantitatif, %, num/den, qualitatif ; baseline/cibles ; désagrégation)
4. **Bibliothèque d’indicateurs** + indicateurs corporates (agrégation multi-projets)
5. **Formulaires / collecte** liés aux indicateurs
6. **Activités / chronogramme** (proche PTBA / Gantt)
7. **Analytics + dashboards** (projet / global / bailleur)
8. **Reporting + workflow d’approbation** (trimestriel, annuel)
9. **Droits d’accès** (rôles × unité × projet)
10. **Fichiers & commentaires collaboratifs**

**Ce que LogAlto ne résout pas assez (notre différenciation FieldProof) :**

- Offline-first robuste + sync idempotente
- Chaîne de confiance des preuves (hash, doublons, GPS, revue humaine)
- Lien fort **activité PTBA ↔ preuve ↔ indicateur ↔ livrable convention**
- Barèmes d’évaluation de performance type PADAAM (note /20 → renouvellement)

---

## 3. Architecture informationnelle cible

```
Organisation (CCR-B / IFRIZ-B / CIP-RIZ-AO / …)
 └── Unité / Pôle / Pays (ex. ATDA5, PDA)
      └── Convention / Financement (PADAAM, FIPA, EnDev…)
           └── Cadre logique / Théorie du changement / Cadre de résultats
                └── Objectifs → Effets → Produits → Activités
                     └── Indicateurs (IOV) + cibles + barèmes
           └── PTBA annuel (OS → Résultat → Action → Activité + budget + source)
                └── Activités planifiées (période, responsable, coût)
                     └── Réalisations terrain (FieldProof)
                          └── Preuves (photo/GPS/docs) [collecté→sync→revu→validé]
                          └── Valeurs d’indicateurs (calculées ou saisies)
                     └── Rapports (activité, trimestriel, annuel, convention)
```

**Règle d’or :** une preuve ou une observation terrain doit toujours pouvoir remonter à :
`Organisation → Convention/Projet → Élément de cadre logique → Ligne PTBA → Indicateur(s)`.

---

## 4. Modules de l’app complète FieldProof

### M0 — Administration & gouvernance
- Organisations, unités, rôles (Admin, Coord. S&E, Chef projet, Agent terrain, Auditeur, Bailleur lecture)
- Utilisateurs, invitations, journal d’audit
- Paramètres : vocabulaire du cadre (Impact/Effet/Produit ou OS/R/Action…)

### M1 — Conventions & projets
- Fiche convention (bailleur, dates, montant, clauses de performance)
- Projets liés à une ou plusieurs conventions
- Statuts : conception, en cours, clôturé, renouvelé / non renouvelé
- Pièces jointes (PDF signés type Convention Subside Rikolto)

### M2 — Théorie du changement & cadre logique
- ToC visuelle (hypothèses, voies de changement) — phase 2
- Cadre logique multi-niveaux **configurables** (comme LogAlto)
- Import Excel du cadre (format type annexe IFRIZ)
- Indicateurs avec : référence, cibles annuelles, barème de notation, définition, source de vérification
- Indicateurs financiers séparés (qualité pièces, taux exécution, livrables, collaboration)

### M3 — PTBA / PTA / chronogramme budgétaire
- Structure hiérarchique **exactement comme vos PTBA** :
  - `OS` (Objectif spécifique)
  - `R` (Résultat)
  - `Action`
  - `Activité` (+ IOV, unité, responsable, acteurs, montant, source financement)
- Alignement PTBA ↔ cadre logique (chaque activité PTBA mappe ≥1 output/effet)
- Suivi d’exécution physique (% activité) et financière (budget vs réalisé)
- Export Excel PTBA / import depuis Excel existant

### M4 — Collecte terrain & preuves (cœur FieldProof actuel)
- Formulaires offline (web + mobile Capacitor)
- Photos, GPS, documents, hash, détection doublons
- Statuts preuve : collecté / synchronisé / en revue / validé / conflit
- Liaison obligatoire à une **activité PTBA** (et optionnellement à un indicateur)

### M5 — Suivi des indicateurs (indicator tracking)
- Saisie manuelle (cumul ou période)
- **Calcul auto** depuis formulaires / preuves validées
  - Ex. « Nombre de contrats de marché écrits » ← fiches contrats FIPA validées
  - Ex. « Nombre de sessions de renforcement » ← activités PTBA marquées réalisées + preuves
- Désagrégation : sexe, jeunes, pôle/département/commune, handicap…
- Historique + graphiques baseline/cible/réalisé

### M6 — Reporting & évaluations
- Générateur de :
  - Rapport d’activité (période)
  - Rapport trimestriel / semestriel
  - Rapport annuel organisation (agrège tous les projets)
  - Rapport de convention (type rapport global IFRIZ–PADAAM)
- Sections auto-remplies : tableau indicateurs, avancement PTBA, liste preuves, cartes, photos sélectionnées
- Workflow d’approbation (rédacteur → S&E → Direction → bailleur)
- **Score de performance convention** (formule type 70 % cadre logique + 30 % financiers) → décision renouvellement

### M7 — Analytics & tableaux de bord
- Dashboard organisation / projet / bailleur / pôle
- Cartes (PostGIS), séries temporelles, taux d’exécution
- Export Power BI / Excel (interop avec vos `.pbix` existants)

### M8 — Bibliothèque & standards
- Bibliothèque d’indicateurs (sectoriels : riz, genre, jeunesse, OPA…)
- Indicateurs corporates partagés entre projets (agrégation HQ / CIP-RIZ-AO)
- Canevas MAEP / ATDA importables

---

## 5. Chaîne de valeur « comment ça alimente le cadre de résultats »

### Exemple concret Bénin (IFRIZ × PADAAM)

1. **Planification :** import PTBA 2026 + cadre logique annoté dans FieldProof.
2. **Terrain :** un conseiller enregistre « Session renforcement CA » liée à `Activité 1.1.1.1`, avec liste participants + photos GPS.
3. **Sync :** données → serveur ; preuves passent en `synchronisé` puis revue.
4. **Indicateurs :**
   - IOV « Nombre de session » du PTBA ← +1
   - Indicateur cadre logique lié (si mappé) ← mis à jour
5. **PTBA :** % physique et financier de l’action se recalculent.
6. **Rapport :** le rapport trimestriel tire automatiquement tableaux + preuves validées.
7. **Évaluation :** la grille barème (3 / 2 / 1 pts) se remplit ; note globale oriente le renouvellement.

**Sans preuve validée → pas de “réalisé certifié”** (le réalisé déclaré reste “non vérifié”).

---

## 6. Comparaison LogAlto vs FieldProof (positionnement)

| Capacité | LogAlto | FieldProof AI |
|----------|---------|---------------|
| Multi-projets / logframe / indicateurs | ★★★★★ | ★★★★☆ (à construire, même ambition) |
| Formulaires & analytics | ★★★★★ | ★★★★☆ |
| Reporting + workflow | ★★★★ (plan +) | ★★★★☆ (priorité ONG Bénin) |
| PTBA budgétaire africain (OS/R/Action/Activité) | ★★☆☆☆ (activités génériques) | ★★★★★ (modèle natif) |
| Offline-first sync idempotente | ★★☆☆☆ | ★★★★★ |
| Vérification preuves (hash, doublons, GPS, revue) | ★☆☆☆☆ | ★★★★★ |
| Barèmes convention / renouvellement | ★★☆☆☆ | ★★★★★ (cas PADAAM) |
| Contexte filière / OPA Afrique de l’Ouest | ★★☆☆☆ | ★★★★★ (ancrage CCR-B, IFRIZ, CIP-RIZ-AO) |

---

## 7. Modèle de données (entités clés)

`Organization` → `OrgUnit` → `User`/`Role`  
`Donor` → `Convention` → `Project`  
`TheoryOfChange` (optionnel)  
`ResultsFramework` → `RFNode` (goal/outcome/output…) → `Indicator` → `IndicatorValue`  
`PTBA` → `PTBANode` (OS/R/Action/Activity) → budget lines  
`ActivityRealization` → `Evidence` → `ReviewDecision`  
`FormTemplate` → `FormSubmission`  
`Report` → sections + workflow  
Liens : `Activity↔RFNode`, `Activity↔Indicator`, `Evidence↔Activity`, `FormSubmission↔Indicator`

---

## 8. Roadmap produit (pour une app “complète”)

| Phase | Contenu | Durée indicative |
|-------|---------|------------------|
| **MVP actuel** | Preuves offline, sync, GPS/photo/hash | En cours |
| **P1** | Organisations, projets, conventions, PTBA import Excel, liaison activité↔preuve | 2–3 sem. |
| **P2** | Cadre logique + indicateurs + cibles + barèmes + calcul auto | 3–4 sem. |
| **P3** | Générateur rapports (activité, convention, annuel) + workflow | 2–3 sem. |
| **P4** | Dashboards, agrégation multi-projets, bibliothèque indicateurs | 2–3 sem. |
| **P5** | ToC visuelle, Power BI embed, mobile Capacitor packagé | 3–4 sem. |

---

## 9. Prochaine décision de construction

Pour rester dans la continuité des actions FieldProof **et** coller à LogAlto + Bénin, l’ordre recommandé est :

1. Modèle de données **Convention → Projet → PTBA → Activité**
2. Import PTBA Excel (format IFRIZ 2026)
3. Forcer toute preuve à une activité PTBA
4. Cadre logique + indicateurs (import annexe IFRIZ)
5. Rapport d’activité auto + score convention

---

*Document produit le 30 décembre 2026 — FieldProof AI*
