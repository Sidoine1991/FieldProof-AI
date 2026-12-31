# Prompt vidéo didacticiel FieldProof AI (pour Minimax AI / IA vidéo)

**Supersedes :** rien (premier prompt vidéo).  
**Lié depuis :** GUIDE_UTILISATION_A_Z.md, README.  
**User :** « je veux ien une video de didacelle , je veux envoer un prompre a mnuas ai pour faire le didacel ».

Copie **le bloc « PROMPT À COLLER »** dans Minimax AI.  
Si l’outil limite à 6–10 s : un chapitre = un clip, puis assemble.

---

## PROMPT À COLLER

```
Create a clear, professional educational explainer video (10–12 minutes total if possible; otherwise a series of short clips to stitch later) for a web software product called "FieldProof AI".

LANGUAGE: French narration (voice-over), calm female or male professional African/Francophone narrator. On-screen UI text can stay French as in the product. Subtitles in French.

STYLE:
- Clean SaaS product demo / software tutorial style
- Soft documentary lighting, modern NGO/tech aesthetic (greens, earth tones, light backgrounds — NOT purple neon AI clichés)
- Mix of: (1) realistic screen-recording style of a web app UI, (2) short field b-roll (rural West Africa: farmers, field agent with phone, tablet), (3) simple animated diagrams
- No flashy cyberpunk, no glowing purple UI, no stock “AI brain” clichés
- Pace: didactic, step-by-step, pauses after each instruction so a first-time user can follow

PRODUCT CONTEXT (accurate):
FieldProof AI is an offline-first Monitoring & Evaluation (M&E) platform for NGOs.
- FIELD mode: field agents collect activities, GPS, photos (evidence) offline, then sync
- ADMIN mode: HQ / M&E validates evidence, views budget analytics, indicators, reports, alerts, AI assistants
- Critical rule spoken clearly: "L’IA propose, elle ne valide jamais une preuve. La validation est humaine."
- Demo login shown on screen: admin@demo.fieldproof.local / demo-admin-change-me
- URLs on screen: App http://127.0.0.1:5173 — API http://127.0.0.1:8000/docs

STRUCTURE — CHAPTERS WITH NARRATION (French):

CHAPITRE 0 — Intro (30s)
Visual: logo "FieldProof AI", map West Africa subtle, then split screen Terrain | Admin.
VO: « FieldProof AI relie le terrain et le siège. L’agent collecte même sans réseau. Le S&E contrôle, valide les preuves, suit le budget et produit les rapports. »

CHAPITRE 1 — Connexion (30s)
Visual: login page of a clean web app.
VO: « Ouvrez l’application. Connectez-vous avec le compte démo. Après connexion, choisissez le mode Terrain ou Admin en haut de l’écran. »

CHAPITRE 2 — Mode Terrain : collecter (2 min)
Visual: form "Enregistrer une activité" with fields: Activité PTBA (dropdown), Titre, Description, GPS checkbox, Photo upload. Then local list "pending".
VO: « En mode Terrain, sélectionnez d’abord une activité PTBA — c’est obligatoire. Saisissez le titre, ajoutez une description, activez le GPS, joignez une photo comme preuve. Enregistrez sur l’appareil : les données restent locales tant que vous n’avez pas synchronisé. »

CHAPITRE 3 — Synchroniser (45s)
Visual: offline badge then online, button Synchroniser, statuses change to synced.
VO: « Hors ligne, tout est sauvegardé sur le téléphone. Dès que le réseau revient, appuyez sur Synchroniser. Les activités et preuves montent vers le serveur. »

CHAPITRE 4 — Admin : tableau de bord (1 min)
Visual: Admin dashboard KPIs: activités sync, preuves en revue, validées.
VO: « Passez en mode Admin. Le tableau de bord montre ce qui arrive du terrain : activités synchronisées et preuves en attente. »

CHAPITRE 5 — Revue des preuves (1 min)
Visual: table of evidence, buttons Valider / Rejeter / Info. Highlight that AI does NOT auto-validate.
VO: « Ouvrez Revue preuves. Validez ou rejetez chaque photo. Important : l’intelligence artificielle ne valide jamais une preuve. Seul le S&E décide. »

CHAPITRE 6 — Bénéficiaires et indicateurs (1 min)
Visual: beneficiaries list, attendance, indicator table, button Recalculer indicateurs.
VO: « Les bénéficiaires et présences alimentent le suivi. Dans Suivi indicateurs, vous pouvez recalculer les valeurs à partir des présences et des activités. »

CHAPITRE 7 — Budget analytique (45s)
Visual: budget summary: prévu, engagé, dépensé, payé.
VO: « L’onglet Budget montre la finance analytique du projet : prévu, engagé, payé. Ce n’est pas une comptabilité générale. »

CHAPITRE 8 — Rapports et workflow (1 min 30s)
Visual: generate report, AI draft sections, then buttons Soumettre revue → Approuver → Publier. Status flow draft → in_review → approved → published.
VO: « Générez un brouillon de rapport avec aide IA. Puis faites circuler le document : soumettre en revue, approuver, publier. Chaque étape est tracée. »

CHAPITRE 9 — Alertes et 5 assistants IA (1 min)
Visual: alert scan results; then assistant picker with 5 names: Project Analyst, Reporting Assistant, Risk Detection, Data Quality, Recommendation Engine. Show response card with Sources, Période, Limites, Confiance, Disclaimer.
VO: « Lancez un scan d’alertes pour détecter preuves en retard, écarts finance ou indicateurs. Puis utilisez les cinq assistants IA. Chaque réponse affiche ses sources, sa période, ses limites et un niveau de confiance — jamais un fait absolu. »

CHAPITRE 10 — Conclusion (30s)
Visual: animated chain: Terrain → Sync → Revue → Indicateurs/Budget → Rapport.
VO: « En résumé : collecter sur le terrain, synchroniser, valider les preuves, suivre résultats et budget, publier le rapport. FieldProof AI documente la preuve du terrain jusqu’au siège. »

END SCREEN:
Text: FieldProof AI — Démo didacticielle v0.7
Guide: docs/GUIDE_UTILISATION_A_Z.md
Compte démo: admin@demo.fieldproof.local

MUSIC: soft acoustic / African-inspired light instrumental, low volume under narration, no lyrics.
ASPECT RATIO: 16:9
CAMERA: mostly UI close-ups and medium shots; occasional wide field b-roll.
```

---

## Si Minimax coupe en clips courts

Envoie **un prompt par scène** (Chapitre 0 à 10) avec :

```
Same style as FieldProof AI French didactic series: clean NGO SaaS tutorial, French VO, no purple neon AI clichés, show web UI steps clearly. Scene: [COLLER LE CHAPITRE ICI]. Duration ~30–90 seconds. End with a short freeze on the key button (Synchroniser / Valider / Publier / etc.).
```

Ordre de montage : 0 → 1 → 2 → 3 → 4 → 5 → 6 → 7 → 8 → 9 → 10.

---

## Variante ultra-courte (60–90 s — teaser)

```
French 75-second product teaser for FieldProof AI. Split-screen: field agent with phone photographing a training session in rural West Africa, then HQ analyst validating photo evidence on a laptop dashboard. On-screen titles in French: Collecter hors ligne → Synchroniser → Valider les preuves → Rapport. Narration: « FieldProof AI : du terrain au rapport, avec preuves contrôlées. L’IA propose, l’humain valide. » Clean, warm, professional. No purple neon. 16:9.
```

---

## Conseils Minimax

1. Génère d’abord le **teaser 75 s** pour valider le style.  
2. Ensuite les chapitres 2, 5, 8 (les plus pédagogiques).  
3. Assemble dans CapCut / Clipchamp / DaVinci.  
4. Idéalement, remplace les faux écrans IA par de **vrais enregistrements** de http://127.0.0.1:5173/ et garde Minimax pour intros, transitions et b-roll terrain.
