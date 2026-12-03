# Calma WorkSpace

Application web de réservation de salles pour un centre de travail et de révision, réalisée en **Scrum**.

> **Équipe :** Ayoub-Ben-Hamed, GHF-git, medaziz-eloun
> **Board :** [GitHub Projects](https://github.com/users/Ayoub-Ben-Hamed/projects/1)

## Stack
Django + Bootstrap + SQLite + pytest

## Setup & Run

```bash
git clone https://github.com/Ayoub-Ben-Hamed/calma-workspace.git
cd calma-workspace
python -m venv venv
source venv/bin/activate          # Windows : venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo        # comptes + 6 salles + réservations de demain
python manage.py runserver
```

Ouvrir http://127.0.0.1:8000. Bootstrap est servi en local : l'application fonctionne sans Internet.

| Compte | Rôle |
|---|---|
| `gerant` | Gérant |
| `accueil` | Agent de suivi |
| `caisse` | Agent de paiement |
| `amel`, `nour`, `slim` | Clients (étudiante, développeur, entrepreneur) |

Mot de passe de tous les comptes : `calma2026!`

## Tests

```bash
pytest            # 71 tests
```

La CI (`.github/workflows/tests.yml`) lance `makemigrations --check`, `check` et `pytest` sur chaque push et chaque PR.

## État du projet

| Sprint | Objectif | Avancement |
|---|---|---|
| 1 | Inscription par profil, connexion, rôles, gestion des salles, recherche de disponibilités | Terminé, **une tâche de tests restée ouverte** (US6) |
| 2 | Réservation seul / en groupe, règles de chevauchement, capacité, durée, battement, « Mes réservations » | **Partiellement terminé** : le temps de battement n'est appliqué que d'un côté (#19), la revue de sprint n'est pas finie |
| 3 | Prix avant confirmation, encaissement, reçu, planning du jour | Non démarré (backlog) |

Détail des user stories, de l'estimation et des critères d'acceptation : [docs/product-backlog.md](docs/product-backlog.md).
Comptes rendus de sprint : [docs/sprints/](docs/sprints/).

## Fonctionnalités

| Module | Rôle | Règles métier |
|---|---|---|
| `accounts` | Utilisateurs, profils, rôles, contrôle d'accès | `decorators.py` (`role_required`) |
| `rooms` | Salles, équipements, règles, tarifs, recherche | `services.py` (`available_rooms`) |
| `reservations` | Réservations, natures, règles de réservation | `services.py` (capacité, durée, battement, chevauchement) |

## Ce qui n'existe pas encore

- Le **prix** d'une réservation (US12) : le modèle ne stocke pas de montant.
- L'**encaissement** et le **reçu** (US13, US14).
- Le **planning du jour** (US15).
- L'**annulation** d'une réservation (US16).
- Les **notifications**, l'**abonnement mensuel**, l'**autorisation parentale** et le **tableau de bord** (US17 à US20).

Ces éléments sont dans le product backlog et ne sont pas encore planifiés sur le board.
