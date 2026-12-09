"""US13 – record a payment; US14 – receipt numbering."""
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from notifications import services as notify
from reservations.models import Reservation

from .models import Payment


def next_receipt_number(year=None) -> str:
    """RC-<year>-<5-digit sequence>, restarting every year."""
    year = year or timezone.localdate().year
    prefix = f"RC-{year}-"
    last = (Payment.objects.filter(receipt_number__startswith=prefix)
            .order_by("-receipt_number").values_list("receipt_number", flat=True).first())
    seq = int(last.rsplit("-", 1)[1]) + 1 if last else 1
    return f"{prefix}{seq:05d}"


@transaction.atomic
def record_payment(*, reservation, method, cashier) -> Payment:
    reservation = Reservation.objects.select_for_update().get(pk=reservation.pk)
    if reservation.status != Reservation.Status.CONFIRMED:
        raise ValidationError("Seule une réservation confirmée peut être encaissée.")
    if Payment.objects.filter(reservation=reservation).exists():
        raise ValidationError("Cette réservation est déjà payée.")
    try:
        payment = Payment.objects.create(
            reservation=reservation, amount=reservation.price, method=method,
            cashier=cashier, receipt_number=next_receipt_number(),
        )
    except IntegrityError as exc:  # two cashiers at the same time
        raise ValidationError("Cette réservation vient d'être encaissée.") from exc
    notify.payment_recorded(payment)
    return payment
