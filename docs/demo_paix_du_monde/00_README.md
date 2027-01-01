# Pack de demonstration FieldProof : Paix du Monde Sans Frontieres

Supersedes: scenario IFRIZ/riz pour les demos recruteurs (IFRIZ reste dans le code mais hors demo PMSF).  
Linked from: docs/GUIDE_UTILISATION_A_Z.md et seed `app.seed_paix_du_monde`.  
User: « Paie du monde sans frontières… concevoir de A à Z… garder jalousement sur GitHub ».

Ce dossier contient les **intrants fictifs** utilises pour peupler et demontrer FieldProof AI.

Caractere : **fiction de demonstration**. Aucune institution reelle ne certifie ce pack.

## Contenu

| Fichier | Role |
| --- | --- |
| 01_organisation_fiche.md | Identite de l'ONG et couverture 16 pays |
| 02_document_de_projet.md | Document de projet sur 12 mois (2026) |
| 03_convention_bailleur.md | Convention fictive avec le bailleur |
| 04_cadre_logique_indicateurs.md | Objectifs, resultats, indicateurs |
| 05_ptba_12_mois.md | Plan de travail budgetise mensuel |
| 06_budget_par_pays.csv | Enveloppes 80k a 600k EUR par pays |
| 07_procedures_me.md | Collecte, preuves, validation |
| 08_modeles/ | Fiches de presence, listes, PV |
| 09_jeu_donnees_activites.csv | Activites datees pour saisie / seed |
| 10_preuves/ | Photos terrain et inventaire |

## Chaine FieldProof visee

1. Organisation et convention saisies
2. Projet, cadre logique, PTBA, budget
3. Activites terrain et preuves
4. Revue S&E, indicateurs, rapports

## Profondeur

- Detail complet : Mali, Burkina Faso, Niger
- Fiches et budgets pour les 13 autres pays du programme

## Seed applicatif

Script backend : `python -m app.seed_paix_du_monde`  
(ne remplace pas IFRIZ automatiquement ; a lancer explicitement)

## Style

Redaction sobre, dates et montants explicites, libelles stables pour l'import.
