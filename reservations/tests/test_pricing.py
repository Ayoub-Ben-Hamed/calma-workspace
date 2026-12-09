"""US12 – voir le prix (à l'heure ou à la journée) avant de confirmer."""
from datetime import timedelta
from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone

from reservations.models import Reservation
from reservations.pricing import DAILY, HOURLY, calendar_days, compute_price, started_hours
from reservations.services import create_reservation
from rooms.models import Room


class FakeRoom:
    def __init__(self, hourly, daily):
        self.hourly_price, self.daily_price = Decimal(hourly), Decimal(daily)


class TestComputePrice:
    def test_started_hours_are_rounded_up(self, slot):
        start, _ = slot(10)
        assert started_hours(start, start + timedelta(minutes=60)) == 1
        assert started_hours(start, start + timedelta(minutes=61)) == 2
        assert started_hours(start, start + timedelta(minutes=30)) == 1

    def test_hourly_price_when_cheaper(self, slot):
        start, _ = slot(10)
        quote = compute_price(FakeRoom("8.00", "50.00"), start, start + timedelta(hours=1, minutes=30))
        assert (quote.hours, quote.hourly_total, quote.mode, quote.amount) == (2, Decimal("16.00"), HOURLY, Decimal("16.00"))

    def test_daily_price_when_cheaper(self, slot):
        start, _ = slot(9)
        quote = compute_price(FakeRoom("15.00", "90.00"), start, start + timedelta(hours=8))
        assert quote.hourly_total == Decimal("120.00")
        assert (quote.days, quote.mode, quote.amount) == (1, DAILY, Decimal("90.00"))

    def test_tie_goes_to_hourly(self, slot):
        start, _ = slot(9)
        assert compute_price(FakeRoom("10", "40"), start, start + timedelta(hours=4)).mode == HOURLY

    def test_slot_over_midnight_counts_two_days(self, slot):
        start, _ = slot(22)
        assert calendar_days(start, start + timedelta(hours=3)) == 2

    def test_slot_ending_exactly_at_midnight_is_one_day(self, slot):
        start, _ = slot(20)
        assert calendar_days(start, start + timedelta(hours=4)) == 1

    def test_free_room(self, slot):
        start, end = slot(10)
        assert compute_price(FakeRoom("0", "0"), start, end).amount == Decimal("0.00")

    def test_inverted_slot_is_rejected(self, slot):
        start, end = slot(10)
        with pytest.raises(ValueError):
            compute_price(FakeRoom("1", "1"), end, start)


@pytest.mark.django_db
class TestPriceOnBooking:
    @pytest.fixture
    def room(self, make_room):
        return make_room("Salle Groupe A", room_type=Room.Type.GROUP, capacity=8,
                         hourly_price=Decimal("15.00"), daily_price=Decimal("90.00"))

    def data(self, room, **kw):
        day = (timezone.localdate() + timedelta(days=1)).isoformat()
        d = {"room": room.pk, "reservation_type": "meeting", "date": day,
             "start_time": "14:00", "end_time": "16:30", "persons": 4, "participants": ""}
        d.update(kw)
        return d

    def test_price_is_saved_on_the_reservation(self, client_user, room, slot):
        start, _ = slot(14)
        r = create_reservation(client=client_user, room=room, start=start, end=start + timedelta(hours=2),
                               persons=3, reservation_type=Reservation.Type.MEETING)
        assert (r.price, r.pricing_mode) == (Decimal("30.00"), HOURLY)

    def test_recap_shows_price_before_creating(self, login_as, client_user, room):
        response = login_as(client_user).post(reverse("reservations:create"), self.data(room))
        html = response.content.decode()
        assert "Récapitulatif" in html and "45,00 DT" in html and "3 h commencée(s)" in html
        assert not Reservation.objects.exists()

    def test_confirming_creates_with_the_quoted_price(self, login_as, client_user, room):
        login_as(client_user).post(reverse("reservations:create"), self.data(room, confirm="1"))
        assert Reservation.objects.get().price == Decimal("45.00")

    def test_broken_rule_is_shown_before_the_recap(self, login_as, client_user, room):
        html = login_as(client_user).post(reverse("reservations:create"), self.data(room, persons=20)).content.decode()
        assert "Capacité dépassée" in html and "Récapitulatif" not in html
