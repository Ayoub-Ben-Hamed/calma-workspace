from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models


class Equipment(models.Model):
    """A piece of equipment a room can have (Wi-Fi, tableau blanc, projecteur…)."""

    name = models.CharField("nom", max_length=80, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "équipement"

    def __str__(self) -> str:
        return self.name


class Room(models.Model):
    """A bookable room, configured by the manager (US4, US5, US6)."""

    class Type(models.TextChoices):
        INDIVIDUAL = "individual", "Individuelle"
        GROUP = "group", "Groupe"
        MEETING = "meeting", "Réunion"
        TRAINING = "training", "Formation"

    name = models.CharField("nom", max_length=80, unique=True)
    room_type = models.CharField("type", max_length=20, choices=Type.choices)
    capacity = models.PositiveIntegerField("capacité", validators=[MinValueValidator(1)])
    equipment = models.ManyToManyField(Equipment, blank=True, verbose_name="équipements")
    description = models.TextField(blank=True)
    # US6 – rules and prices
    max_duration_hours = models.PositiveIntegerField(
        "durée maximale (h)", default=4, validators=[MinValueValidator(1)]
    )
    buffer_minutes = models.PositiveIntegerField("temps de battement (min)", default=15)
    hourly_price = models.DecimalField(
        "prix à l'heure (DT)", max_digits=8, decimal_places=2, validators=[MinValueValidator(Decimal("0"))]
    )
    daily_price = models.DecimalField(
        "prix à la journée (DT)", max_digits=8, decimal_places=2, validators=[MinValueValidator(Decimal("0"))]
    )
    is_active = models.BooleanField("active", default=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "salle"
        constraints = [
            models.CheckConstraint(condition=models.Q(capacity__gte=1), name="room_capacity_gte_1"),
            models.CheckConstraint(condition=models.Q(max_duration_hours__gte=1), name="room_max_duration_gte_1"),
        ]

    def __str__(self) -> str:
        return self.name
