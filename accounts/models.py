from datetime import date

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
    # US18 – parental authorization for minor pupils
    birth_date = models.DateField("date de naissance", null=True, blank=True)
    parent_name = models.CharField("nom du parent", max_length=150, blank=True)
    parent_phone = models.CharField("téléphone du parent", max_length=20, blank=True)
    parental_authorization_at = models.DateTimeField("autorisation validée le", null=True, blank=True)
    parental_authorization_by = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL, related_name="+", verbose_name="validée par"
    )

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

    @property
    def age(self):
        if not self.birth_date:
            return None
        today = date.today()
        return today.year - self.birth_date.year - ((today.month, today.day) < (self.birth_date.month, self.birth_date.day))

    @property
    def is_minor(self) -> bool:
        """A pupil is considered minor unless a birth date proves they are 18 or older."""
        if self.role != self.Role.PUPIL:
            return False
        return self.age is None or self.age < 18

    @property
    def needs_parental_authorization(self) -> bool:
        return self.is_minor and self.parental_authorization_at is None

    def __str__(self) -> str:
        return self.get_full_name() or self.username
