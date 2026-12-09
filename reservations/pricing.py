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
    amount: Decimal       # amount to pay (after discount)
    base_amount: Decimal = None  # cheapest tariff before discount
    discount_percent: int = 0

    @property
    def mode_label(self) -> str:
        return "à l'heure" if self.mode == HOURLY else "à la journée"


def started_hours(start: datetime, end: datetime) -> int:
    return math.ceil((end - start) / timedelta(hours=1))


def calendar_days(start: datetime, end: datetime) -> int:
    first = timezone.localtime(start).date()
    last = timezone.localtime(end - timedelta(microseconds=1)).date()
    return (last - first).days + 1


def compute_price(room, start: datetime, end: datetime, client=None) -> PriceQuote:
    """Hourly price = started hours × hourly price; daily price = calendar days × daily price.
    The cheaper of the two is applied (ties go to the hourly price).
    US17 – a client with an active subscription on the reservation day gets a discount."""
    if end <= start:
        raise ValueError("end must be after start")
    hours, days = started_hours(start, end), calendar_days(start, end)
    hourly_total = (room.hourly_price * hours).quantize(Decimal("0.01"), ROUND_HALF_UP)
    daily_total = (room.daily_price * days).quantize(Decimal("0.01"), ROUND_HALF_UP)
    mode, base = (HOURLY, hourly_total) if hourly_total <= daily_total else (DAILY, daily_total)
    discount = subscriber_discount(client, start)
    amount = (base * (100 - discount) / 100).quantize(Decimal("0.01"), ROUND_HALF_UP)
    return PriceQuote(hours, hourly_total, days, daily_total, mode, amount, base, discount)


def subscriber_discount(client, start) -> int:
    if client is None or not getattr(client, "pk", None):
        return 0
    from billing.services import active_subscription  # avoid an import cycle
    from django.conf import settings

    return settings.CALMA_SUBSCRIBER_DISCOUNT if active_subscription(client, timezone.localtime(start).date()) else 0
