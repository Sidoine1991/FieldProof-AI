# Cahier des charges — FieldProof AI
Version 0.1 — 27 décembre 2026

## 1. Vision
Plateforme de suivi opérationnel pour ONG permettant de planifier des activités, collecter des données et conserver des preuves sur le terrain, même sans Internet. À la reconnexion, les données sont synchronisées et soumises à des contrôles de qualité. L'IA signale des anomalies pour revue humaine; elle ne certifie pas automatiquement la réalité d'une activité.

## 2. Utilisateurs
- Administrateur plateforme
- Administrateur ONG
- Responsable de projet
- Agent de terrain
- Responsable suivi-évaluation
- Auditeur en lecture seule

## 3. Périmètre MVP
- Organisations, projets et activités
- Formulaire de collecte utilisable hors connexion
- Photos, documents et coordonnées GPS (facultatifs)
- Persistance locale et file d'attente durable
- Synchronisation avec reprise après interruption
- API idempotente
- Statuts: local, en attente, synchronisé, erreur, conflit, validé
- Tableau de bord simple et journal de synchronisation

## 4. Hors périmètre initial
Gestion avancée des bénéficiaires et paiements, signature qualifiée, biométrie, décision automatique de fraude, intégrations ERP et certification automatique des preuves.

## 5. Architecture
- Frontend: React + TypeScript + Vite
- Mode web: PWA installable
- Mobile: Capacitor pour empaqueter le même frontend sur Android/iOS
- Stockage local: IndexedDB via Dexie
- Backend: Python + FastAPI
- Base: PostgreSQL + PostGIS
- Fichiers: stockage objet privé compatible S3 en production
- API REST versionnée `/api/v1`
- Déploiement local: Docker Compose

## 6. Exigences offline-first
1. Toute saisie est enregistrée localement avant confirmation à l'utilisateur.
2. UUID généré sur l'appareil pour chaque entité et opération.
3. File d'attente persistante, indépendante de la durée de vie de la page.
4. Synchronisation déclenchée au retour du réseau et manuellement.
5. Reprise avec délai progressif en cas d'échec.
6. Idempotence serveur: rejouer une opération ne crée pas de doublon.
7. Les conflits sont visibles et arbitrés; aucun écrasement silencieux.
8. L'application affiche clairement l'état de synchronisation.
9. Les limites de stockage du navigateur et les restrictions d'arrière-plan mobile doivent être prises en compte; tester sur appareils réels.

## 7. Données
Activité: UUID, organisation, projet, titre, description, date d'activité, auteur, date locale de création, date de réception serveur, version et état de synchronisation.

Preuve: UUID, activité liée, nom/type/taille du fichier, hash SHA-256, GPS et précision si disponibles, date déclarée de capture, date de réception serveur, clé de stockage et statut de revue.

Ne collecter que les données personnelles strictement nécessaires. Définir les durées de conservation et les droits d'accès avec l'ONG pilote.

## 8. Sécurité
TLS en production, mots de passe hachés, JWT à durée courte et rotation des refresh tokens, RBAC par organisation/projet, secrets hors dépôt, chiffrement des sauvegardes et du stockage objet, journaux sans données sensibles. Pour les données sensibles hors ligne, définir un modèle de menace et un chiffrement local avec clé protégée par mécanisme natif.

## 9. API MVP
- `GET /health`
- `POST /api/v1/sync/activities`
À venir: bootstrap projets, upload de preuves via URL pré-signée, accusés de réception, gestion des conflits et audit.

## 10. Contrôles IA phase 2
- Détection de doublons par hash
- OCR de justificatifs
- Contrôles date/site/activité
- Détection de valeurs aberrantes
- Signalement de réutilisation potentielle de photos
- Score explicable de risque avec revue humaine obligatoire

## 11. Tests d'acceptation
- Créer une activité en mode avion et la retrouver après redémarrage.
- Revenir en ligne et synchroniser.
- Rejouer le même operation_id sans doublon.
- Interrompre une synchronisation et la reprendre.
- Rendre visible un conflit concurrent.
- Refuser les accès non autorisés.
- Vérifier la suppression selon les règles de conservation.

## 12. Plan de réalisation
Sprint 0: parcours et modèle de données.
Sprint 1: API, base et interface.
Sprint 2: IndexedDB, formulaires et preuves.
Sprint 3: synchronisation idempotente et reprise.
Sprint 4: GPS, photos et stockage objet.
Sprint 5: sécurité, tests terrain et tableau de bord.
Sprint 6: contrôles IA et pilote ONG.

## 13. Hypothèses à confirmer
Identifier une ONG pilote, ses formulaires, ses indicateurs, ses zones d'intervention, les appareils utilisés, le volume de preuves, les contraintes de connectivité et les règles de protection des données.
