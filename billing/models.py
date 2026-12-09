from django.conf import settings
from django.db import models

from reservations.models import Reservation


class Payment(models.Model):
    class Method(models.TextChoices):
        CASH = "cash", "Espèces"
        CARD = "card", "Carte bancaire"
        TRANSFER = "transfer", "Virement / D17"

    reservation = models.OneToOneField(Reservation, on_delete=models.PROTECT, related_name="payment")
    amount = models.DecimalField("montant (DT)", max_digits=9, decimal_places=2)
    method = models.CharField("mode de paiement", max_length=20, choices=Method.choices)
    paid_at = models.DateTimeField("payé le", auto_now_add=True)
    cashier = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="payments_received")
    receipt_number = models.CharField("n° de reçu", max_length=20, unique=True)

    class Meta:
        ordering = ["-paid_at"]
        verbose_name = "paiement"

    def __str__(self) -> str:
        return f"{self.receipt_number} · {self.amount} DT"
