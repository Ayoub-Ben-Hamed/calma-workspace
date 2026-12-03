"""Load demo data: staff accounts, clients and rooms.

Usage: python manage.py seed_demo
All demo accounts use the password ``calma2026!``.
"""
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import User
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


class Command(BaseCommand):
    help = "Create demo users and rooms (idempotent)."

    @transaction.atomic
    def handle(self, *args, **options):
        for username, first, last, role in USERS:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={"first_name": first, "last_name": last, "role": role, "email": f"{username}@calma.tn"},
            )
            if created:
                user.set_password(PASSWORD)
                user.save()
        for name, kind, capacity, equipment, max_h, buffer, hourly, daily in ROOMS:
            room, _ = Room.objects.update_or_create(
                name=name,
                defaults={"room_type": kind, "capacity": capacity, "max_duration_hours": max_h,
                          "buffer_minutes": buffer, "hourly_price": Decimal(hourly), "daily_price": Decimal(daily)},
            )
            room.equipment.set([Equipment.objects.get_or_create(name=e)[0] for e in equipment])
        self.stdout.write(self.style.SUCCESS(
            f"Demo data ready ({User.objects.count()} comptes, {Room.objects.count()} salles). "
            f"Mot de passe de tous les comptes : {PASSWORD}"))
