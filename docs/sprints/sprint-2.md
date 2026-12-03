# Sprint 2 — 2026-12-09 → 2026-12-22

**Objectif :** un client peut réserver une salle, seul ou en groupe, sans chevauchement et dans le
respect de la capacité, de la durée maximale et du temps de battement.

**Résultat :** partiellement atteint. Les quatre user stories sont mergées, mais une règle métier
est incorrecte et trois tâches de tests ne sont pas terminées.

## Ce qui a été livré

| US | Titre | PR | État |
|---|---|---|---|
| US8 | Réserver une salle seul ou en groupe | #65 | Livré, tests incomplets |
| US9 | Empêcher les chevauchements | #66 | Livré |
| US10 | Capacité, durée maximale et temps de battement | #66 | Livré **avec un bug** |
| US11 | Consulter mes réservations | #68 | Livré, tests incomplets |

17 points mergés sur 17. 71 tests au vert à la fin du sprint (mais 3 tests de règle manquent).

## Revue de sprint

- Le module `reservations` a été construit en trois PR (US8, US9/US10, US11). C'est le découpage
  qui a le mieux marché : chaque PR a un seul objectif clair et le modèle est stabilisé avant
  d'ajouter les règles.
- Le prix n'a **pas** été mis dans le modèle `Reservation`, même si le formulaire du sprint 3
  (US12) le prévoyait. On préfère stabiliser les règles de réservation avant d'ajouter une
  donnée financière au modèle : on ne pourra plus changer le calcul facilement après coup.
- Les règles de réservation sont regroupées dans `validate_booking()`, qui renvoie **toutes** les
  erreurs d'un coup. C'est apprecié à la revue : l'utilisateur ne corrige pas une erreur à la fois.

## 🐛 Bug trouvé en revue : le temps de battement n'est appliqué que d'un côté

Dans `reservations.services.conflicting_reservations`, le filtre est :

```python
start__lt=end + buffer, end__gt=start
```

Le battement est pris en compte pour la réservation **précédente**, mais pas pour la réservation
**suivante**. Avec un battement de 15 min et une réservation existante de 10:00 à 11:00, une
réservation de 11:05 à 12:00 est acceptée alors qu'il ne reste que 5 minutes de battement.

- Reproduction : issue #19
- Correctif : PR #67, **en attente de revue, pas encore mergée**
- Conséquence : le critère d'acceptation *« moins de battement minutes entre deux réservations :
  refusé »* de US10 n'est pas satisfait en production.

## Tâches non terminées

| Tâche | Issue | Pourquoi |
|---|---|---|
| US8 – Tests | #14 | le critère « la réservation apparaît dans *Mes réservations* » ne pouvait pas être testé avant US11 |
| US10 – Validation battement | #16 | le cas n'est pas implémenté (bug ci-dessus) |
| US10 – Un test unitaire par règle | #16 | il manque le test du battement, c'est ce qui a laissé passer le bug |
| US11 – Tests | #17 | le test qui vérifie le contenu de chaque ligne n'est pas écrit |
| Sprint 2 – Revue de code et tests de non-régression | #20 | les scénarios US10 n'ont pas été rejoués |

## Rétrospective

**Ce qui a bien marché :** le découpage US8 / US9-US10 / US11, et le fait de regrouper toutes les
règles dans un seul point d'entrée.

**Ce qui a moins bien marché :** on a écrit le test du chevauchement mais pas celui du battement,
parce que le battement «marchait » sur les scénarios qu'on avait imaginés. La revue de code
l'a rattrapé, mais il a fallu un cas limite bien construit pour le voir.

**Décision pour le sprint 3 :** avant de merger une règle métier, on écrit **le** test qui
vérifie la condition aux bornes (exactement à la limite, et juste au-delà). C'est la règle qui
aurait évité le bug.

## À faire au début du sprint 3

1. Relire et merger la PR #67 (correction du battement).
2. Reprendre la tâche « US6 – Tests » (#21).
3. Reprendre la tâche « Sprint 2 – Revue de code et tests de non-régression » (#20).
4. Fermer les tâches de tests restées ouvertes (#14, #16, #17).
5. Démarrer US12 (prix avant confirmation).
