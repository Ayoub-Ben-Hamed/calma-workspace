"""US13 – record a payment; US14 – receipt numbering."""
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from notifications import services as notify
from reservations.models import Reservation

from .models import Payment, Subscription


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


def active_subscription(client, on_date=None):
    on_date = on_date or timezone.localdate()
    return Subscription.objects.filter(client=client, start_date__lte=on_date, end_date__gte=on_date).first()


def one_month_after(day):
    """Same day next month (clamped to the month's last day), minus one day."""
    year, month = (day.year + 1, 1) if day.month == 12 else (day.year, day.month + 1)
    for d in (day.day, 30, 29, 28):
        try:
            return day.replace(year=year, month=month, day=d) - timedelta(days=1)
        except ValueError:
            continue


@transaction.atomic
def sell_subscription(*, client, method, cashier, start_date=None) -> Subscription:
    if not client.is_client:
        raise ValidationError("Seul un client peut souscrire un abonnement.")
    start = start_date or timezone.localdate()
    end = one_month_after(start)
    if Subscription.objects.filter(client=client, start_date__lte=end, end_date__gte=start).exists():
        raise ValidationError(f"{client} a déjà un abonnement sur cette période.")
    sub = Subscription.objects.create(client=client, start_date=start, end_date=end, method=method, cashier=cashier,
                                      amount=Decimal(settings.CALMA_SUBSCRIPTION_PRICE))
    notify.notify(client, f"Abonnement activé du {start:%d/%m/%Y} au {end:%d/%m/%Y} : "
                          f"-{settings.CALMA_SUBSCRIBER_DISCOUNT} % sur vos réservations.")
    return sub
