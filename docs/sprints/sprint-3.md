# Sprint 3 — 2026-12-23 → 2027-01-05

**Objectif :** le prix est calculé à l'heure ou à la journée, l'agent de paiement encaisse et émet
un reçu, et l'agent de suivi dispose du planning du jour.

**Résultat :** atteint, et en avance : les quatre user stories (14 points) et les cinq bonus
(US16 à US20) sont mergés depuis le 2026-12-09, avant la date prévue du sprint. 161 tests au vert
sur `main` (contre 71 à la fin du sprint 2).

## Ce qui a été livré

| US | Titre | PR | Auteur | Revue | État |
|---|---|---|---|---|---|
| US12 | Voir le prix (à l'heure ou à la journée) avant de confirmer | #72 | medaziz-eloun | aucune | Livré |
| US13 | Enregistrer un paiement | #72 | medaziz-eloun | aucune | Livré |
| US14 | Générer un reçu (page + PDF) | #72 | medaziz-eloun | aucune | Livré |
| US15 | Planning du jour de toutes les salles | #74 | GHF-git | approuvée (medaziz-eloun) | Livré |

14 points mergés sur 14.

**Bonus (backlog « Could ») :**

| US | Titre | PR | Auteur | Revue |
|---|---|---|---|---|
| US16 | Annuler une réservation | #76 | Ayoub-Ben-Hamed | approuvée (medaziz-eloun) |
| US17 | Abonnement mensuel | #79 | Ayoub-Ben-Hamed | approuvée (medaziz-eloun) |
| US18 | Autorisation parentale pour les mineurs | #78 | GHF-git | approuvée (Ayoub-Ben-Hamed) |
| US19 | Notifications | #77 | medaziz-eloun | approuvée (Ayoub-Ben-Hamed) |
| US20 | Tableau de bord et présences | #80 | GHF-git | approuvée (Ayoub-Ben-Hamed) |

**Reprise du sprint 2 et documentation :**

| Sujet | PR | Revue |
|---|---|---|
| Correction du temps de battement (issue #19) | #67 | aucune |
| Conception sprint 2 : séquence, états, classes, captures | #70 | aucune |
| Tests US11 : contenu de chaque ligne de « Mes réservations » | #71 | aucune |
| Tests US6 (battement = 0) et US8 | #73 | aucune |
| Conception sprint 3 : activité « planning », séquence « encaisser », captures | #75 | aucune |
| Menu du gérant regroupé, correctifs autorisations parentales | #81 | approuvée (medaziz-eloun) |
| README après le sprint 3 | #82 | approuvée (GHF-git) |

Diagrammes : `docs/uml/sprint-3/` (activité du planning, séquence d'encaissement).
Captures : `docs/screens/sprint-3/` (récapitulatif du prix, caisse, encaissement, reçu, planning)
et `docs/screens/bonus/`.

## Revue de sprint

- **Prix (US12).** Le prix est calculé par `reservations/pricing.py` (`compute_price`) et affiché
  sur une étape de récapitulatif avant la création. Le tarif le plus avantageux est retenu (heure ou
  journée), les heures commencées sont dues, et le prix est **enregistré sur la réservation** au
  moment de la confirmation : un changement de tarif ultérieur ne modifie pas les réservations passées.
- **Encaissement et reçu (US13, US14).** Un paiement par réservation au plus (`test_cannot_pay_twice`),
  une réservation annulée ne peut pas être payée, et les numéros de reçu se suivent par année.
  Le reçu existe en page et en PDF ; un client ne voit que ses propres reçus.
- **Planning du jour (US15).** Les réservations du jour sont regroupées par salle sur une frise
  8 h → 22 h ; les salles actives sans réservation apparaissent aussi. L'agent de suivi et le
  gérant y ont accès, les autres rôles sont refusés.
- **Découpage.** US12 était prévue sur sa propre branche (`feature/us12-price-preview`) ; elle a
  été livrée dans la même PR que US13 et US14 (#72). La PR est cohérente (prix puis encaissement
  du même prix) mais plus longue à relire.

## Tâches non terminées

| Tâche | Issue / PR | Pourquoi |
|---|---|---|
| Sprint 2 – Revue de code et tests de non-régression | #20 | toujours ouverte : les scénarios de US10 n'ont pas été rejoués formellement |
| Refonte de l'interface (système de design, accueil par rôle, résumé de réservation en direct) | #83 | ouverte, en revue : 161 tests au vert, CI au vert, aucune règle métier ni migration modifiée ; il manque l'approbation d'un coéquipier (l'auteur ne peut pas approuver sa propre PR) |

US13, US14 et US15 n'ont jamais eu d'issue ni de tâches sur le board : leur avancement n'apparaît
pas dans le suivi du sprint.

## Rétrospective

**Ce qui a bien marché :**

- Les actions décidées à la fin du sprint 2 ont été faites en premier : la correction du
  battement (#67) est mergée, les tâches de tests restées ouvertes sont fermées (#71, #73 ;
  issues #19, #21, #40, #44, #48, #53, #55, #57).
- La règle « tester la condition aux bornes » a été appliquée : `test_slot_ending_exactly_at_midnight_is_one_day`,
  `test_tie_goes_to_hourly`, `test_a_slot_leaving_exactly_the_buffer_is_accepted`,
  `test_a_booking_of_the_maximum_duration_is_accepted`. Aucune issue de bug n'a été ouverte pendant ce sprint.
- Le travail est réparti entre les trois membres (4 à 5 PR chacun), et les cinq bonus sont livrés
  en plus des 14 points prévus.

**Ce qui a moins bien marché :**

- 5 des 13 PR #70 à #82 ont été mergées **sans revue d'un coéquipier** (#70, #71, #72, #73, #75),
  dont #72 qui contient toute la logique financière (prix, paiement, reçu).
- Ces 13 PR ont été mergées le soir du 2026-12-09 en une heure et demie (21 h 41 → 23 h 13 UTC).
  Ce rythme laisse très peu de temps pour relire, et explique en partie les PR non revues.
- US12 a été regroupée avec US13 et US14, et US13 à US15 n'avaient pas d'issue : le board ne
  reflétait pas le travail réel pendant le sprint.

**Actions pour la suite :**

1. Protéger la branche `main` : au moins une approbation d'un coéquipier avant de merger.
2. Une user story = une issue avec ses tâches **avant** de commencer, et une PR par user story.
3. Rejouer les scénarios de non-régression de US10 et fermer #20.
4. Relire et merger #83 (refonte de l'interface) avant la soutenance.
