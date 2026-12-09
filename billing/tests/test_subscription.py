"""US17 – abonnement mensuel (−20 %)."""
from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone

from billing.models import Subscription
from billing.services import active_subscription, one_month_after, sell_subscription
from reservations.pricing import compute_price


class TestOneMonth:
    @pytest.mark.parametrize("start,end", [
        (date(2026, 11, 27), date(2026, 12, 26)),
        (date(2026, 12, 15), date(2027, 1, 14)),
        (date(2027, 1, 31), date(2027, 2, 27)),  # no 31 Feb → clamp to 28, minus one day
    ])
    def test_end_date(self, start, end):
        assert one_month_after(start) == end


@pytest.mark.django_db
class TestSubscription:
    def test_cashier_sells_one_month(self, client_user, cashier):
        sub = sell_subscription(client=client_user, method="cash", cashier=cashier)
        assert sub.amount == Decimal("60.00") and sub.start_date == timezone.localdate()
        assert active_subscription(client_user) == sub

    def test_overlapping_subscription_is_refused(self, client_user, cashier):
        sell_subscription(client=client_user, method="cash", cashier=cashier)
        with pytest.raises(ValidationError, match="déjà un abonnement"):
            sell_subscription(client=client_user, method="card", cashier=cashier)

    def test_staff_cannot_subscribe(self, front_desk, cashier):
        with pytest.raises(ValidationError):
            sell_subscription(client=front_desk, method="cash", cashier=cashier)

    def test_subscriber_gets_20_percent_on_new_reservations(self, client_user, cashier, make_reservation):
        sell_subscription(client=client_user, method="cash", cashier=cashier)
        r = make_reservation()  # 2 h × 8 DT = 16 DT
        assert r.price == Decimal("12.80")

    def test_discount_only_inside_the_period(self, client_user, cashier, make_room):
        sell_subscription(client=client_user, method="cash", cashier=cashier)
        room = make_room()
        later = timezone.now() + timedelta(days=45)
        quote = compute_price(room, later, later + timedelta(hours=1), client=client_user)
        assert quote.discount_percent == 0 and quote.amount == Decimal("8.00")

    def test_recap_shows_the_discount(self, login_as, client_user, cashier, make_room):
        from rooms.models import Room
        sell_subscription(client=client_user, method="cash", cashier=cashier)
        room = make_room(room_type=Room.Type.INDIVIDUAL)
        day = (timezone.localdate() + timedelta(days=1)).isoformat()
        html = login_as(client_user).post(reverse("reservations:create"), {
            "room": room.pk, "reservation_type": "personal_task", "date": day,
            "start_time": "10:00", "end_time": "12:00", "persons": 1}).content.decode()
        assert "Remise abonné : −20 %" in html and "12,80 DT" in html

    def test_cashier_page_sells_subscription(self, login_as, cashier, client_user):
        login_as(cashier).post(reverse("billing:subscriptions"), {"client": client_user.pk, "method": "card"})
        assert Subscription.objects.filter(client=client_user).exists()

    def test_client_cannot_open_cashier_page(self, login_as, client_user):
        assert login_as(client_user).get(reverse("billing:subscriptions")).status_code == 403
