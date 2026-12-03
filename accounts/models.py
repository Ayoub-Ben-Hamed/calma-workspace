from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """A person using Calma WorkSpace: a client (4 profiles) or a staff member (3 roles)."""

    class Role(models.TextChoices):
        STUDENT = "student", "Étudiant"
        PUPIL = "pupil", "Élève du secondaire"
        DEVELOPER = "developer", "Développeur"
        ENTREPRENEUR = "entrepreneur", "Entrepreneur"
        MANAGER = "manager", "Gérant"
        FRONT_DESK = "front_desk", "Agent de suivi"
        CASHIER = "cashier", "Agent de paiement"

    # The 4 public profiles vs. the 3 staff roles.
    CLIENT_ROLES = (Role.STUDENT, Role.PUPIL, Role.DEVELOPER, Role.ENTREPRENEUR)
    STAFF_ROLES = (Role.MANAGER, Role.FRONT_DESK, Role.CASHIER)

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.STUDENT)
    phone = models.CharField(max_length=20, blank=True)

    @property
    def is_client(self) -> bool:
        return self.role in self.CLIENT_ROLES

    @property
    def is_manager(self) -> bool:
        return self.role == self.Role.MANAGER or self.is_superuser

    @property
    def is_front_desk(self) -> bool:
        return self.role == self.Role.FRONT_DESK

    @property
    def is_cashier(self) -> bool:
        return self.role == self.Role.CASHIER

    def __str__(self) -> str:
        return self.get_full_name() or self.username
