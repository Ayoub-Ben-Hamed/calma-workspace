"""Load demo data: staff accounts, clients, rooms and a day of reservations (tomorrow).

Usage: python manage.py seed_demo
All demo accounts use the password ``calma2026!``.
"""
from datetime import datetime, time, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from reservations.models import Reservation
from reservations.pricing import compute_price
from rooms.models import Equipment, Room

PASSWORD = "calma2026!"

USERS = [
    ("gerant", "Mouna", "Gharbi", User.Role.MANAGER),
    ("accueil", "Karim", "Ben Salah", User.Role.FRONT_DESK),
    ("caisse", "Rania", "Trabelsi", User.Role.CASHIER),
    ("amel", "Amel", "Jaziri", User.Role.STUDENT),
    ("nour", "Nour", "Kammoun", User.Role.DEVELOPER),
    ("slim", "Slim", "Chaabane", User.Role.ENTREPRENEUR),
]

ROOMS = [
    ("Salle Calme 1", Room.Type.INDIVIDUAL, 1, ["Wi-Fi", "Lampe de bureau"], 4, 10, "6.00", "35.00"),
    ("Salle Calme 2", Room.Type.INDIVIDUAL, 2, ["Wi-Fi", "Prises USB"], 4, 10, "8.00", "45.00"),
    ("Salle Groupe A", Room.Type.GROUP, 6, ["Wi-Fi", "Tableau blanc"], 4, 15, "15.00", "90.00"),
    ("Salle Groupe B", Room.Type.GROUP, 8, ["Wi-Fi", "Tableau blanc", "Écran"], 4, 15, "18.00", "110.00"),
    ("Salle Réunion", Room.Type.MEETING, 10, ["Wi-Fi", "Projecteur", "Visioconférence"], 3, 20, "25.00", "150.00"),
    ("Salle Formation", Room.Type.TRAINING, 20, ["Wi-Fi", "Projecteur", "Tableau blanc", "Micro"], 8, 30, "40.00", "250.00"),
]

RESERVATIONS = [
    ("amel", "Salle Calme 1", Reservation.Type.INDIVIDUAL_REVISION, 9, 0, 12, 0, 1, ""),
    ("amel", "Salle Groupe A", Reservation.Type.GROUP_REVISION, 14, 0, 16, 0, 4, "Sana\nOmar\nIlyes"),
    ("nour", "Salle Calme 2", Reservation.Type.PERSONAL_TASK, 10, 0, 13, 0, 1, ""),
    ("slim", "Salle Réunion", Reservation.Type.MEETING, 9, 30, 11, 0, 6, "Équipe produit"),
    ("slim", "Salle Formation", Reservation.Type.GROUP_TRAINING, 13, 0, 18, 0, 15, "Formation Django"),
]


class Command(BaseCommand):
    help = "Create demo users, rooms and a day of reservations (idempotent)."

    @transaction.atomic
    def handle(self, *args, **options):
        for username, first, last, role in USERS:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={"first_name": first, "last_name": last, "role": role, "email": f"{username}@calma.tn"},
            )
            if created:
                user.set_password(PASSWORD)
                if role == User.Role.PUPIL:
                    user.birth_date = timezone.localdate().replace(year=timezone.localdate().year - 16)
                    user.parent_name, user.parent_phone = "Mme Masmoudi", "22 456 789"
                    user.parental_authorization_at = timezone.now()
                    user.parental_authorization_by = User.objects.filter(username="accueil").first()
                user.save()
        for name, kind, capacity, equipment, max_h, buffer, hourly, daily in ROOMS:
            room, _ = Room.objects.update_or_create(
                name=name,
                defaults={"room_type": kind, "capacity": capacity, "max_duration_hours": max_h,
                          "buffer_minutes": buffer, "hourly_price": Decimal(hourly), "daily_price": Decimal(daily)},
            )
            room.equipment.set([Equipment.objects.get_or_create(name=e)[0] for e in equipment])
        if not Reservation.objects.exists():
            self._reservations()
        self.stdout.write(self.style.SUCCESS(
            f"Demo data ready ({User.objects.count()} comptes, {Room.objects.count()} salles, "
            f"{Reservation.objects.count()} réservations). Mot de passe de tous les comptes : {PASSWORD}"))

    def _reservations(self):
        day = timezone.localdate() + timedelta(days=1)
        for username, room_name, kind, h1, m1, h2, m2, persons, participants in RESERVATIONS:
            room = Room.objects.get(name=room_name)
            start = timezone.make_aware(datetime.combine(day, time(h1, m1)))
            end = timezone.make_aware(datetime.combine(day, time(h2, m2)))
            quote = compute_price(room, start, end)
            Reservation.objects.create(
                client=User.objects.get(username=username), room=room, reservation_type=kind,
                persons=persons, participants=participants, start=start, end=end,
                price=quote.amount, pricing_mode=quote.mode,
            )
