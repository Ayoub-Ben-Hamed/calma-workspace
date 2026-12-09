"""US15 – daily planning of every room for the front desk."""
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta

from django.utils import timezone

from rooms.models import Room

from .models import Reservation

DAY_START, DAY_END = 8, 22  # timeline shown from 08:00 to 22:00


@dataclass
class RoomDay:
    room: Room
    reservations: list = field(default_factory=list)


def day_bounds(day: date):
    tz = timezone.get_current_timezone()
    start = timezone.make_aware(datetime.combine(day, time.min), tz)
    return start, start + timedelta(days=1)


def bar_position(reservation, day: date):
    """Left offset and width (in %) of a reservation on the DAY_START–DAY_END timeline."""
    span = (DAY_END - DAY_START) * 60
    origin = timezone.make_aware(datetime.combine(day, time(DAY_START)))
    start = max(0, min(span, (reservation.start - origin) / timedelta(minutes=1)))
    end = max(0, min(span, (reservation.end - origin) / timedelta(minutes=1)))
    return round(start / span * 100, 2), round(max(end - start, 0) / span * 100, 2)


def daily_planning(day: date) -> list[RoomDay]:
    """One entry per active room (plus inactive rooms that still have bookings that day)."""
    start, end = day_bounds(day)
    reservations = (Reservation.objects.filter(start__lt=end, end__gt=start, status=Reservation.Status.CONFIRMED)
                    .select_related("client", "room", "payment").order_by("start"))
    by_room: dict[int, RoomDay] = {r.pk: RoomDay(r) for r in Room.objects.filter(is_active=True)}
    for res in reservations:
        res.bar_left, res.bar_width = bar_position(res, day)
        by_room.setdefault(res.room_id, RoomDay(res.room)).reservations.append(res)
    return sorted(by_room.values(), key=lambda rd: rd.room.name)
