"""Booking rules for US8: the nature of the reservation must match the room type
and the number of persons.

The overlap / capacity / duration / buffer rules are added by US9 and US10.
"""
from django.core.exceptions import ValidationError
from django.db import transaction

from .models import Reservation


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


def validate_booking(*, room, start, end, persons, reservation_type):
    """Run the booking rules; raise ValidationError listing the problems."""
    if end <= start:
        raise ValidationError("L'heure de fin doit être après l'heure de début.")
    if not room.is_active:
        raise ValidationError(f"La salle « {room} » n'est pas disponible.")
    check_type_rules(room, reservation_type, persons)


@transaction.atomic
def create_reservation(*, client, room, start, end, persons, reservation_type, participants=""):
    validate_booking(room=room, start=start, end=end, persons=persons, reservation_type=reservation_type)
    return Reservation.objects.create(
        client=client, room=room, start=start, end=end, persons=persons,
        reservation_type=reservation_type, participants=participants.strip(),
    )
