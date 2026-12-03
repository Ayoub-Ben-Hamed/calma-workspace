# Sprint 1 — 2026-11-25 → 2026-12-08

**Objectif :** un visiteur peut créer un compte selon son profil, se connecter, et le gérant peut
configurer les salles et un client peut chercher une salle disponible.

**Résultat :** atteint, sauf une tâche de tests restée ouverte.

## Ce qui a été livré

| US | Titre | PR | État |
|---|---|---|---|
| US1 | S'inscrire en choisissant son profil | #61 | Livré |
| US2 | Se connecter et se déconnecter | #61 | Livré |
| US3 | Rôles du personnel et contrôle d'accès | #62 | Livré |
| US4 | Créer une salle | #63 | Livré |
| US5 | Modifier ou désactiver une salle | #63 | Livré |
| US6 | Règles et tarifs d'une salle | #63 | Livré, tests incomplets |
| US7 | Rechercher une salle disponible | #64 | Livré |

20 points livrés sur 20. 37 tests au vert à la fin du sprint.

## Revue de sprint

- Le découpage retenu (US1+US2 puis US3, puis US4+US5+US6, puis US7) a bien fonctionné : les PR
  US4/US5/US6 se-complétaient (`Room`, `RoomForm`, vues) et les séparer aurait conduit à des
  branches qui ne compilent pas.
- US7 a été livrée **sans** le filtre sur les salles déjà réservées : le module `reservations`
  n'existait pas encore. Ce critère a été rattrapé au sprint 2 avec US9/US10.
- Le décorateur `role_required` a été livré avec US1/US2 alors qu'il ne servait à rien : il a été
  utilisé dès US3.

## Points à améliorer

- **La tâche « US6 – Tests » n'est pas terminée** (le cas « battement = 0 » n'est pas testé).
  Elle est suivie par l'issue #21 et sera reprise au début du sprint 2.
- On a perdu du temps sur la CI : la première version ne lançait pas `makemigrations --check`, ce
  qui a laissé passer une dérive sur `DEFAULT_AUTO_FIELD`. La CI est maintenant complète.
- Les URLs n'étaient pas homogène (comptes à la racine, salles à la racine aussi). On a décidé
  d'adopter des préfixes : `/compte/`, `/salles/`, `/reservations/`.

## Rétrospective

**Ce qui a bien marché :** une user story par PR, avec la CI qui tourne sur chaque PR. Les revues
ont été rapides parce que chaque PR touchait peu de fichiers.

**Ce qui a moins bien marché :** on a sous-estimé le temps de test. Écrire les tests de
validation de formulaire (capacité, durée, prix) a pris presque autant de temps que la
fonctionnalité elle-même.

**Décision pour le sprint 2 :** on garde une PR par user story, mais on écrit le test **en même
temps** que la fonctionnalité, pas après.
