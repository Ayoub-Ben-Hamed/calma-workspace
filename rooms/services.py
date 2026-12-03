"""Business rules about rooms (kept out of the views so they can be unit-tested)."""
from datetime import date, datetime, time

from django.utils import timezone

from .models import Room


def make_slot(day: date, start: time, end: time) -> tuple[datetime, datetime]:
    """Build timezone-aware start/end datetimes in the centre's local time."""
    tz = timezone.get_current_timezone()
    return (timezone.make_aware(datetime.combine(day, start), tz),
            timezone.make_aware(datetime.combine(day, end), tz))


def available_rooms(start: datetime, end: datetime, persons: int) -> list[Room]:
    """Active rooms that can host `persons` people and are free between `start` and `end`.

    A room is free when no confirmed reservation overlaps the slot, its buffer time included.
    """
    from reservations.services import conflicting_reservations  # avoid an import cycle

    if end <= start:
        raise ValueError("end must be after start")
    candidates = (Room.objects.filter(is_active=True, capacity__gte=persons)
                  .prefetch_related("equipment").order_by("capacity", "hourly_price"))
    return [room for room in candidates if not conflicting_reservations(room, start, end).exists()]
