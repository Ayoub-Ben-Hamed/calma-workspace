"""US19 – in-app notifications about a client's reservations."""
from django.urls import reverse
from django.utils import timezone

from .models import Notification


def _when(reservation):
    start, end = timezone.localtime(reservation.start), timezone.localtime(reservation.end)
    return f"{reservation.room}, le {start:%d/%m/%Y} de {start:%H:%M} à {end:%H:%M}"


def dt(amount):
    """French money format: 18,00 DT."""
    return f"{amount:.2f}".replace(".", ",") + " DT"


def notify(user, message, link=""):
    return Notification.objects.create(user=user, message=message[:255], link=link)


def reservation_confirmed(reservation):
    notify(reservation.client, f"Réservation confirmée : {_when(reservation)} ({dt(reservation.price)}).",
           reverse("reservations:detail", args=[reservation.pk]))


def reservation_cancelled(reservation):
    notify(reservation.client, f"Réservation annulée : {_when(reservation)}.",
           reverse("reservations:detail", args=[reservation.pk]))


def payment_recorded(payment):
    notify(payment.reservation.client,
           f"Paiement reçu ({dt(payment.amount)}) – reçu {payment.receipt_number}.",
           reverse("billing:receipt", args=[payment.pk]))
