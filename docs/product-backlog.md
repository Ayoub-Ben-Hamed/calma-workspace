# Product Backlog – Calma WorkSpace

Priorité MoSCoW (Must / Should / Could) · estimation en points (suite de Fibonacci).

## Totaux par sprint

| Sprint | Dates | Points | Objectif |
|---|---|---|---|
| Sprint 1 | 2026-11-25 → 2026-12-08 | 20 | Un visiteur peut créer un compte selon son profil, se connecter, et chercher une salle disponible configurée par le gérant. |
| Sprint 2 | 2026-12-09 → 2026-12-22 | 17 | Un client peut réserver une salle, seul ou en groupe, sans chevauchement et dans le respect de la capacité, de la durée maximale et du temps de battement. |
| Sprint 3 | 2026-12-23 → 2027-01-05 | 14 | Le prix est calculé à l'heure ou à la journée, l'agent de paiement encaisse et émet un reçu, et l'agent de suivi dispose du planning du jour. |

## Sprint 1

| ID | User story | Priorité | Points | Branche | État |
|---|---|---|---|---|---|
| [US1](https://github.com/Ayoub-Ben-Hamed/calma-workspace/issues/3) | En tant que **visiteur**, je veux créer un compte en choisissant mon profil (étudiant, élève, développeur, entrepreneur) afin d'utiliser le service. | Must | 3 | `feature/us1-us2-auth` | Livré |
| [US2](https://github.com/Ayoub-Ben-Hamed/calma-workspace/issues/5) | En tant qu'**utilisateur**, je veux me connecter et me déconnecter de façon sécurisée afin de protéger mon compte. | Must | 3 | `feature/us1-us2-auth` | Livré |
| [US3](https://github.com/Ayoub-Ben-Hamed/calma-workspace/issues/6) | En tant que **gérant**, je veux créer les comptes du personnel afin que chacun n'accède qu'aux fonctionnalités de son rôle. | Must | 2 | `feature/us3-staff-roles` | Livré |
| [US4](https://github.com/Ayoub-Ben-Hamed/calma-workspace/issues/10) | En tant que **gérant**, je veux créer une salle (nom, type, capacité, équipements) afin que les clients puissent la réserver. | Must | 3 | `feature/us4-us6-rooms` | Livré |
| [US5](https://github.com/Ayoub-Ben-Hamed/calma-workspace/issues/11) | En tant que **gérant**, je veux modifier ou désactiver une salle afin que l'offre reste à jour. | Must | 2 | `feature/us4-us6-rooms` | Livré |
| [US6](https://github.com/Ayoub-Ben-Hamed/calma-workspace/issues/12) | En tant que **gérant**, je veux fixer la durée maximale, le temps de battement et les prix d'une salle. | Must | 2 | `feature/us4-us6-rooms` | Livré (tests complétés au sprint 3, #73) |
| [US7](https://github.com/Ayoub-Ben-Hamed/calma-workspace/issues/13) | En tant que **client**, je veux chercher les salles disponibles selon la date, le créneau et le nombre de personnes. | Must | 5 | `feature/us7-availability-search` | Livré |

## Sprint 2

| ID | User story | Priorité | Points | Branche | État |
|---|---|---|---|---|---|
| [US8](https://github.com/Ayoub-Ben-Hamed/calma-workspace/issues/14) | En tant que **client**, je veux réserver une salle seul ou en groupe en choisissant la nature de la réservation. | Must | 5 | `feature/us8-booking` | Livré (tests complétés au sprint 3, #73) |
| [US9](https://github.com/Ayoub-Ben-Hamed/calma-workspace/issues/15) | En tant que **client**, je veux que le système refuse les réservations qui se chevauchent. | Must | 5 | `feature/us9-us10-booking-rules` | Livré |
| [US10](https://github.com/Ayoub-Ben-Hamed/calma-workspace/issues/16) | En tant que **client**, je veux que le système bloque les réservations au-delà de la capacité, de la durée maximale ou sans temps de battement. | Must | 5 | `feature/us9-us10-booking-rules` | Livré ; bug [#19](https://github.com/Ayoub-Ben-Hamed/calma-workspace/issues/19) corrigé au sprint 3 (#67) |
| [US11](https://github.com/Ayoub-Ben-Hamed/calma-workspace/issues/17) | En tant que **client**, je veux voir mes réservations afin d'en garder le suivi. | Should | 2 | `feature/us11-my-reservations` | Livré (tests complétés au sprint 3, #71) |

## Sprint 3

| ID | User story | Priorité | Points | Branche / PR | État |
|---|---|---|---|---|---|
| [US12](https://github.com/Ayoub-Ben-Hamed/calma-workspace/issues/18) | En tant que **client**, je veux voir le prix (à l'heure ou à la journée) avant de confirmer. | Must | 3 | #72 (avec US13, US14) | Livré |
| US13 | En tant qu'**agent de paiement**, je veux enregistrer un paiement. | Must | 3 | #72 | Livré |
| US14 | En tant qu'**agent de paiement**, je veux générer un reçu. | Must | 3 | #72 | Livré |
| US15 | En tant qu'**agent de suivi**, je veux voir le planning du jour de toutes les salles. | Must | 5 | #74 | Livré |

## Backlog « Could » (bonus)

Livrés pendant le sprint 3 : US16 annulation (#76) · US17 abonnement mensuel (#79) · US18 autorisation parentale (#78) · US19 notifications (#77) · US20 tableau de bord et présences (#80). Bilan du sprint : [sprint-3.md](sprints/sprint-3.md).

## Critères d'acceptation

Les critères d'acceptation complets sont dans le corps de chaque issue du board.
