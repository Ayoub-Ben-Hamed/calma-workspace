from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from rooms.models import Room


class Reservation(models.Model):
    """A booking of a room by a client (US8)."""

    class Type(models.TextChoices):
        INDIVIDUAL_REVISION = "individual_revision", "Révision individuelle"
        PERSONAL_TASK = "personal_task", "Tâche personnelle"
        GROUP_REVISION = "group_revision", "Révision en groupe"
        MEETING = "meeting", "Réunion de travail"
        GROUP_TRAINING = "group_training", "Formation de groupe"

    class Status(models.TextChoices):
        CONFIRMED = "confirmed", "Confirmée"
        CANCELLED = "cancelled", "Annulée"

    # Natures for a single person; the others need at least 2 persons.
    INDIVIDUAL_TYPES = (Type.INDIVIDUAL_REVISION, Type.PERSONAL_TASK)

    # Which room types can host which reservation type.
    COMPATIBLE_ROOMS = {
        Type.INDIVIDUAL_REVISION: (Room.Type.INDIVIDUAL, Room.Type.GROUP),
        Type.PERSONAL_TASK: (Room.Type.INDIVIDUAL, Room.Type.GROUP),
        Type.GROUP_REVISION: (Room.Type.GROUP, Room.Type.MEETING),
        Type.MEETING: (Room.Type.MEETING, Room.Type.GROUP),
        Type.GROUP_TRAINING: (Room.Type.TRAINING,),
    }

    client = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="reservations")
    room = models.ForeignKey(Room, on_delete=models.PROTECT, related_name="reservations", verbose_name="salle")
    reservation_type = models.CharField("nature", max_length=30, choices=Type.choices)
    start = models.DateTimeField("début")
    end = models.DateTimeField("fin")
    persons = models.PositiveIntegerField("nombre de personnes", validators=[MinValueValidator(1)])
    participants = models.TextField("participants", blank=True, help_text="Un nom par ligne (réservation de groupe).")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.CONFIRMED)
    # US12 – price computed at booking time (kept even if the room's prices change later)
    price = models.DecimalField("prix (DT)", max_digits=9, decimal_places=2, default=0)
    pricing_mode = models.CharField(
        "tarif appliqué", max_length=10, choices=[("hourly", "À l'heure"), ("daily", "À la journée")], default="hourly"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    # US20 – attendance marked by the front desk
    checked_in_at = models.DateTimeField("arrivée", null=True, blank=True)

    class Meta:
        ordering = ["start"]
        constraints = [
            models.CheckConstraint(condition=models.Q(end__gt=models.F("start")), name="reservation_end_after_start"),
        ]
        indexes = [models.Index(fields=["room", "start", "end"])]

    @property
    def is_group(self) -> bool:
        return self.reservation_type not in self.INDIVIDUAL_TYPES

    @property
    def duration(self):
        return self.end - self.start

    def __str__(self) -> str:
        return f"{self.room} · {self.start:%d/%m/%Y %H:%M} · {self.client}"
