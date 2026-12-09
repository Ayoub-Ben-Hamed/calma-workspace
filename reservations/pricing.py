"""US12 – price of a reservation, per hour or per day, whichever is cheaper."""
import math
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.utils import timezone

HOURLY, DAILY = "hourly", "daily"


@dataclass(frozen=True)
class PriceQuote:
    hours: int            # started hours
    hourly_total: Decimal
    days: int             # calendar days touched by the slot
    daily_total: Decimal
    mode: str             # HOURLY or DAILY
    amount: Decimal

    @property
    def mode_label(self) -> str:
        return "à l'heure" if self.mode == HOURLY else "à la journée"


def started_hours(start: datetime, end: datetime) -> int:
    return math.ceil((end - start) / timedelta(hours=1))


def calendar_days(start: datetime, end: datetime) -> int:
    first = timezone.localtime(start).date()
    last = timezone.localtime(end - timedelta(microseconds=1)).date()
    return (last - first).days + 1


def compute_price(room, start: datetime, end: datetime) -> PriceQuote:
    """Hourly price = started hours × hourly price; daily price = calendar days × daily price.
    The cheaper of the two is applied (ties go to the hourly price)."""
    if end <= start:
        raise ValueError("end must be after start")
    hours, days = started_hours(start, end), calendar_days(start, end)
    hourly_total = (room.hourly_price * hours).quantize(Decimal("0.01"), ROUND_HALF_UP)
    daily_total = (room.daily_price * days).quantize(Decimal("0.01"), ROUND_HALF_UP)
    mode, amount = (HOURLY, hourly_total) if hourly_total <= daily_total else (DAILY, daily_total)
    return PriceQuote(hours, hourly_total, days, daily_total, mode, amount)
