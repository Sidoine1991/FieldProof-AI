# FieldProof AI — guide d’utilisation (démo)

Comment utiliser l’application de A à Z.  
**App :** http://127.0.0.1:5173/ · **API :** http://127.0.0.1:8000/docs  

**Compte démo IFRIZ :** `admin@demo.fieldproof.local` / `demo-admin-change-me`  
**Compte démo PMSF :** `admin.pmsf@demo.fieldproof.local` / `demo-pmsf-change-me` (après `python -m app.seed_paix_du_monde`)  
**Pack recruteurs :** [docs/demo_paix_du_monde/00_README.md](demo_paix_du_monde/00_README.md) — Paix du Monde Sans Frontières (fiction multi-pays).

**Règle simple :** le terrain enregistre ; l’Admin valide. L’IA propose, elle ne valide jamais une preuve.

Didacticiel : http://127.0.0.1:5173/didacticiel.html

---

## 0. Vue d’ensemble

```
TERRAIN                    SERVEUR                 ADMIN / S&E
────────                   ───────                 ──────────
Activité + GPS      →      Sync             →      Tableau de bord
Photo (preuve)      →      Stockage         →      Revue des preuves
Lien PTBA           →      Base M&E         →      Budget / Indicateurs / Rapports
```

Après connexion, basculez avec **Terrain | Admin** en haut de l’écran.

| Mode | Pour qui | À faire |
|------|----------|---------|
| **Terrain** | Agents | Collecter activités et preuves (hors ligne possible) |
| **Admin** | S&E, direction, finance | Valider, suivre, rapporter |

---

## 1. Démarrage

1. Lancer le backend (`uvicorn` port **8000**).  
2. Lancer le frontend (Vite port **5173**).  
3. Si besoin : `python -m app.seed_demo` dans `backend/` (catalogue IFRIZ).  
4. Pour la démo multi-pays PMSF : `python -m app.seed_paix_du_monde` (ne remplace pas IFRIZ).  
5. Ouvrir http://127.0.0.1:5173/ et se connecter.

Sans seed, peu de PTBA / budgets / bénéficiaires seront disponibles.

---

## 2. Parcours Terrain

### 2.1 Enregistrer une activité

1. Mode **Terrain**.  
2. Choisir une **activité PTBA** (obligatoire pour bien synchroniser).  
3. Titre + description.  
4. GPS optionnel.  
5. Photo (preuve) optionnelle.  
6. **Enregistrer sur l’appareil** → stocké en local, en attente de sync.

Hors ligne : ça fonctionne. En ligne : cliquer **Synchroniser**.

### 2.2 Autres onglets (consultation)

Projets, Conventions, Cadre logique, Indicateurs, PTBA, Rapports — surtout en lecture.  
Le cœur du Terrain reste : **collecte + sync**.

### 2.3 À retenir

- Sans PTBA, la sync peut échouer ou rester incomplète.  
- Une photo collectée **n’est pas validée** : elle attend la revue Admin.  
- Une activité « PTBA manquant » peut être reliée plus tard via **Relier au PTBA**.

---

## 3. Parcours Admin

### 3.1 Tableau de bord

Activités synchronisées, preuves en attente / validées, indicateurs, budget.  
Point d’entrée après une sync terrain.

### 3.2 Budget

Suivi **analytique** (pas la compta générale) : prévu → engagé → payé.  
Créer une enveloppe ou consulter le budget de démo.

### 3.3 Bénéficiaires

Registre, présences, modèles de formulaires.  
Les présences servent au recalcul des indicateurs.

### 3.4 Imports

Importer une structure JSON/CSV (convention, projet, PTBA, indicateurs).  
Pas d’import de dossiers organisationnels bruts ni de listes nominatives.

### 3.5 Revue des preuves

**Valider / Rejeter / Demander un complément.**  
Sans validation humaine, pas de « réalisé officiel ».

### 3.6 Indicateurs

Baseline, cible, réalisé, écart.  
Bouton **Recalculer** à partir des présences et activités.

### 3.7 Rapports

1. Type + période (+ convention / projet si besoin) → **Générer un brouillon**.  
2. Optionnel : **Relancer l’aide IA**.  
3. **Soumettre revue** → **Approuver** → **Publier**.

### 3.8 Alertes

**Lancer un scan** pour repérer preuves en attente, budget, indicateurs, brouillons.  
Puis accuser réception ou clore.

### 3.9 Assistants IA

| Assistant | Utilité |
|-----------|---------|
| Analyse de projet | Synthèse activités / preuves / bénéficiaires |
| Aide au reporting | Structurer un rapport |
| Détection de risques | Signaux à surveiller |
| Qualité des données | GPS, PTBA, preuves en attente |
| Recommandations | Pistes d’action |

Chaque réponse indique sources, période, limites et confiance. À vérifier avant d’agir.

---

## 4. Scénario démo (~10 min)

| # | Écran | Action |
|---|-------|--------|
| 1 | Login | Connexion démo ; Terrain vs Admin |
| 2 | Terrain | Activité + PTBA + GPS + photo |
| 3 | Terrain | Synchroniser |
| 4 | Admin → Tableau de bord | Voir l’activité et les KPI |
| 5 | Revue preuves | Valider la photo |
| 6 | Bénéficiaires | Registre + présences |
| 7 | Indicateurs | Recalculer |
| 8 | Budget | Prévu / engagé / payé |
| 9 | Rapports | Brouillon → revue → approbation |
| 10 | Alertes + Assistants | Scan + une question à un assistant |

---

## 5. Checklist rapide

- [ ] Login OK  
- [ ] Terrain : activité + PTBA + sync  
- [ ] Dashboard Admin voit l’activité  
- [ ] Une preuve validée  
- [ ] Indicateurs recalculés  
- [ ] Budget visible  
- [ ] Rapport : brouillon + changement de statut  
- [ ] Scan d’alertes  
- [ ] Assistant avec sources + avertissement  

---

## 6. Limites actuelles (démo)

- Données de démonstration, pas les dossiers réels d’une ONG.  
- Assistants surtout heuristiques (LLM optionnel si clé configurée).  
- Pas encore d’application Android packagée.  
- Formulaires terrain hors ligne encore partiels.

*Guide aligné sur la version 0.9 — Terrain + Admin.*
