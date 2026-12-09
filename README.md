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
pytest            # 161 tests
```

La CI (`.github/workflows/tests.yml`) lance `makemigrations --check`, `check` et `pytest` sur chaque push et chaque PR.

## État du projet

| Sprint | Objectif | Avancement |
|---|---|---|
| 1 | Inscription par profil, connexion, rôles, gestion des salles, recherche de disponibilités | Terminé (la tâche de tests US6, #21, a été fermée au début du sprint 3) |
| 2 | Réservation seul / en groupe, règles de chevauchement, capacité, durée, battement, « Mes réservations » | Terminé (correctif du battement #67 mergé, tâches de tests #14 et #17 fermées au début du sprint 3) |
| 3 | Prix avant confirmation, encaissement, reçu, planning du jour | Terminé (US12 à US15) |
| Bonus | Annulation, notifications, autorisation parentale, abonnement mensuel, tableau de bord | Terminé (US16 à US20) |

Détail des user stories, de l'estimation et des critères d'acceptation : [docs/product-backlog.md](docs/product-backlog.md).
Comptes rendus de sprint : [docs/sprints/](docs/sprints/).

## Fonctionnalités

| Module | Rôle | Règles métier |
|---|---|---|
| `accounts` | Utilisateurs, profils, rôles, contrôle d'accès | `decorators.py` (`role_required`) |
| `rooms` | Salles, équipements, règles, tarifs, recherche | `services.py` (`available_rooms`) |
| `reservations` | Réservations, natures, prix, annulation, planning du jour, tableau de bord | `services.py` (capacité, durée, battement, chevauchement, annulation), `pricing.py` (tarif horaire / journalier), `planning.py` |
| `billing` | Encaissement, reçu (page + PDF), abonnement mensuel | `services.py` (paiement unique, numéro de reçu, abonnement) |
| `notifications` | Notifications internes (réservation, annulation, paiement, abonnement) | `services.py` |

