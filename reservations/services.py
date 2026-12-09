"""Booking rules. Every rule raises ``ValidationError`` with a precise message.

Rules (one function each, so each one has its own unit test):
- US8  check_type_rules     nature vs number of persons and room type
- US10 check_capacity       persons <= room capacity
- US10 check_duration       end - start <= room max duration
- US10 check_not_in_past    start >= now
- US9/US10 check_no_conflict  no overlap with another confirmed reservation,
                              buffer time included
"""
from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from notifications import services as notify
from rooms.models import Room

from .models import Reservation
from .pricing import compute_price


def check_type_rules(room, reservation_type, persons):
    """US8 – an individual nature means exactly 1 person, a group nature at least 2,
    and the room type must be compatible with the nature."""
    errors = []
    if reservation_type in Reservation.INDIVIDUAL_TYPES and persons != 1:
        errors.append("Une réservation individuelle concerne exactement 1 personne.")
    if reservation_type not in Reservation.INDIVIDUAL_TYPES and persons < 2:
        errors.append("Une réservation de groupe nécessite au moins 2 personnes.")
    if room.room_type not in Reservation.COMPATIBLE_ROOMS[reservation_type]:
        label = Reservation.Type(reservation_type).label
        errors.append(f"La salle « {room} » ({room.get_room_type_display()}) ne convient pas à : {label}.")
    if errors:
        raise ValidationError(errors)


def check_capacity(room, persons):
    """US10 – the room cannot host more people than its capacity."""
    if persons > room.capacity:
        raise ValidationError(
            f"Capacité dépassée : la salle « {room} » accueille au maximum {room.capacity} personne(s)."
        )


def check_duration(room, start, end):
    """US10 – the booking cannot be longer than the room's maximum duration."""
    if end - start > timedelta(hours=room.max_duration_hours):
        raise ValidationError(
            f"Durée trop longue : la salle « {room} » se réserve au maximum {room.max_duration_hours} h d'affilée."
        )


def check_not_in_past(start, now=None):
    """US10 – a booking cannot start in the past."""
    if start < (now or timezone.now()):
        raise ValidationError("Impossible de réserver un créneau déjà commencé ou passé.")


def conflicting_reservations(room, start, end, exclude_pk=None):
    """Confirmed reservations of `room` too close to [start, end], buffer included.

    Two bookings A and B of the same room are compatible when
    A.end + buffer <= B.start  or  B.end + buffer <= A.start.

    The buffer is applied on both sides: a booking that starts less than
    ``buffer_minutes`` after the previous one ends is a conflict too.
    """
    buffer = timedelta(minutes=room.buffer_minutes)
    qs = Reservation.objects.filter(
        room=room, status=Reservation.Status.CONFIRMED,
        start__lt=end + buffer, end__gt=start - buffer,
    )
    if exclude_pk:
        qs = qs.exclude(pk=exclude_pk)
    return qs


def check_no_conflict(room, start, end, exclude_pk=None):
    """US9 – a room cannot be booked twice on an overlapping slot."""
    other = conflicting_reservations(room, start, end, exclude_pk).first()
    if other is None:
        return
    local = timezone.localtime
    buffer = room.buffer_minutes
    if other.start < end and start < other.end:
        msg = f"Créneau déjà réservé : la salle « {room} » est occupée de {local(other.start):%H:%M} à {local(other.end):%H:%M}."
    else:
        msg = (f"Temps de battement non respecté : la salle « {room} » exige {buffer} min entre deux réservations "
               f"(réservation voisine de {local(other.start):%H:%M} à {local(other.end):%H:%M}).")
    raise ValidationError(msg)


def check_parental_authorization(client):
    """US18 – a minor pupil needs a validated parental authorization."""
    if client is not None and client.needs_parental_authorization:
        raise ValidationError(
            "Autorisation parentale requise : un élève mineur doit faire valider l'autorisation de son parent à l'accueil."
        )


def validate_booking(*, room, start, end, persons, reservation_type, exclude_pk=None, now=None, client=None):
    """Run every booking rule; raise ValidationError listing the problems."""
    check_parental_authorization(client)
    if end <= start:
        raise ValidationError("L'heure de fin doit être après l'heure de début.")
    if not room.is_active:
        raise ValidationError(f"La salle « {room} » n'est pas disponible.")
    errors = []
    for rule in (
        lambda: check_not_in_past(start, now),
        lambda: check_type_rules(room, reservation_type, persons),
        lambda: check_capacity(room, persons),
        lambda: check_duration(room, start, end),
        lambda: check_no_conflict(room, start, end, exclude_pk),
    ):
        try:
            rule()
        except ValidationError as exc:
            errors.extend(exc.messages)
    if errors:
        raise ValidationError(errors)


@transaction.atomic
def create_reservation(*, client, room, start, end, persons, reservation_type, participants=""):
    # Lock the room row so two simultaneous bookings of the same room are checked one after
    # the other (effective on PostgreSQL/MySQL; SQLite already serialises writes).
    room = Room.objects.select_for_update().get(pk=room.pk)
    validate_booking(room=room, start=start, end=end, persons=persons, reservation_type=reservation_type, client=client)
    quote = compute_price(room, start, end, client=client)
    reservation = Reservation.objects.create(
        client=client, room=room, start=start, end=end, persons=persons,
        reservation_type=reservation_type, participants=participants.strip(),
        price=quote.amount, pricing_mode=quote.mode,
    )
    notify.reservation_confirmed(reservation)
    return reservation


def can_cancel(reservation, now=None) -> bool:
    """US16 – only confirmed, unpaid reservations that have not started yet."""
    return (reservation.status == Reservation.Status.CONFIRMED
            and not hasattr(reservation, "payment")
            and reservation.start > (now or timezone.now()))


@transaction.atomic
def cancel_reservation(reservation, by):
    reservation = Reservation.objects.select_for_update().get(pk=reservation.pk)
    if reservation.client_id != by.pk:
        raise ValidationError("Vous ne pouvez annuler que vos propres réservations.")
    if not can_cancel(reservation):
        raise ValidationError("Cette réservation ne peut plus être annulée (déjà commencée, payée ou annulée).")
    reservation.status = Reservation.Status.CANCELLED
    reservation.save(update_fields=["status"])
    notify.reservation_cancelled(reservation)
    return reservation
