"""US20 – activity indicators for the manager."""
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from django.db.models import Sum
from django.utils import timezone

from billing.models import Payment, Subscription
from rooms.models import Room

from .models import Reservation
from .planning import DAY_END, DAY_START


@dataclass
class RoomStat:
    room: Room
    booked_hours: float
    occupancy: float  # %


@dataclass
class Dashboard:
    start: date
    end: date
    reservations: int
    cancellations: int
    booked_hours: float
    occupancy: float           # % of opening hours booked, all active rooms
    revenue: Decimal           # payments + subscriptions received in the period
    attendance: float | None   # % of finished reservations whose client came
    rooms: list


def _bounds(start: date, end: date):
    tz = timezone.get_current_timezone()
    return (timezone.make_aware(datetime.combine(start, time.min), tz),
            timezone.make_aware(datetime.combine(end + timedelta(days=1), time.min), tz))


def _overlap_hours(res, lo, hi) -> float:
    return max(0.0, (min(res.end, hi) - max(res.start, lo)) / timedelta(hours=1))


def build_dashboard(start: date, end: date, now=None) -> Dashboard:
    now = now or timezone.now()
    lo, hi = _bounds(start, end)
    in_period = Reservation.objects.filter(start__lt=hi, end__gt=lo)
    confirmed = list(in_period.filter(status=Reservation.Status.CONFIRMED).select_related("room"))
    days = (end - start).days + 1
    open_hours_per_room = days * (DAY_END - DAY_START)

    rooms = list(Room.objects.filter(is_active=True))
    per_room = {r.pk: 0.0 for r in rooms}
    for res in confirmed:
        per_room[res.room_id] = per_room.get(res.room_id, 0.0) + _overlap_hours(res, lo, hi)
    booked = sum(per_room.values())
    capacity_hours = open_hours_per_room * len(rooms)

    finished = [r for r in confirmed if r.end <= now]
    attendance = (100 * sum(1 for r in finished if r.checked_in_at) / len(finished)) if finished else None

    revenue = (Payment.objects.filter(paid_at__gte=lo, paid_at__lt=hi).aggregate(s=Sum("amount"))["s"] or Decimal("0")) \
        + (Subscription.objects.filter(created_at__gte=lo, created_at__lt=hi).aggregate(s=Sum("amount"))["s"] or Decimal("0"))

    return Dashboard(
        start=start, end=end, reservations=len(confirmed),
        cancellations=in_period.filter(status=Reservation.Status.CANCELLED).count(),
        booked_hours=round(booked, 1),
        occupancy=round(100 * booked / capacity_hours, 1) if capacity_hours else 0.0,
        revenue=revenue, attendance=round(attendance, 1) if attendance is not None else None,
        rooms=sorted((RoomStat(r, round(per_room[r.pk], 1), round(100 * per_room[r.pk] / open_hours_per_room, 1))
                      for r in rooms), key=lambda s: -s.occupancy),
    )
