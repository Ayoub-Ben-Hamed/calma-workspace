"""US20 – présences et tableau de bord."""
from datetime import datetime, timedelta
from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone

from billing.services import record_payment, sell_subscription
from reservations.dashboard import build_dashboard
from reservations.models import Reservation


def at(day, hour):
    return timezone.make_aware(datetime(day.year, day.month, day.day, hour))


def res(client, room, day, h1, h2, **kw):
    return Reservation.objects.create(client=client, room=room, start=at(day, h1), end=at(day, h2), persons=1,
                                      reservation_type=Reservation.Type.PERSONAL_TASK, price=Decimal("10"), **kw)


@pytest.mark.django_db
class TestDashboardIndicators:
    def test_occupancy_attendance_and_counts(self, client_user, make_room):
        day = timezone.localdate() - timedelta(days=1)
        a, b = make_room("A"), make_room("B")
        res(client_user, a, day, 8, 15, checked_in_at=at(day, 8))         # 7 h, came
        res(client_user, b, day, 10, 17)                                   # 7 h, no-show
        res(client_user, b, day, 18, 20, status=Reservation.Status.CANCELLED)
        d = build_dashboard(day, day)
        assert d.reservations == 2 and d.cancellations == 1
        assert d.booked_hours == 14.0
        assert d.occupancy == 50.0          # 14 h / (2 rooms × 14 h)
        assert d.attendance == 50.0
        assert [s.room.name for s in d.rooms] == ["A", "B"] and d.rooms[0].occupancy == 50.0

    def test_reservation_crossing_the_period_is_clipped(self, client_user, make_room):
        day = timezone.localdate() - timedelta(days=2)
        r = res(client_user, make_room(max_duration_hours=24), day, 20, 23)
        Reservation.objects.filter(pk=r.pk).update(end=at(day + timedelta(days=1), 2))
        assert build_dashboard(day, day).booked_hours == 4.0

    def test_revenue_counts_payments_and_subscriptions(self, client_user, cashier, make_reservation):
        record_payment(reservation=make_reservation(), method="cash", cashier=cashier)   # 16 DT
        sell_subscription(client=client_user, method="cash", cashier=cashier)             # 60 DT
        today = timezone.localdate()
        assert build_dashboard(today, today).revenue == Decimal("76.00")

    def test_no_finished_reservation_means_no_attendance_rate(self, make_room):
        make_room()
        today = timezone.localdate()
        assert build_dashboard(today, today).attendance is None


@pytest.mark.django_db
class TestAttendance:
    def test_front_desk_marks_arrival_today(self, login_as, front_desk, client_user, make_room):
        now = timezone.localtime()
        r = Reservation.objects.create(client=client_user, room=make_room(), start=now, end=now + timedelta(minutes=30),
                                       persons=1, reservation_type=Reservation.Type.PERSONAL_TASK)
        login_as(front_desk).post(reverse("reservations:check_in", args=[r.pk]))
        r.refresh_from_db()
        assert r.checked_in_at is not None

    def test_arrival_cannot_be_marked_another_day(self, login_as, front_desk, make_reservation):
        r = make_reservation()  # tomorrow
        login_as(front_desk).post(reverse("reservations:check_in", args=[r.pk]))
        r.refresh_from_db()
        assert r.checked_in_at is None

    def test_client_cannot_mark_arrival(self, login_as, client_user, make_reservation):
        r = make_reservation()
        assert login_as(client_user).post(reverse("reservations:check_in", args=[r.pk])).status_code == 403


@pytest.mark.django_db
class TestDashboardPage:
    def test_manager_sees_kpis(self, login_as, manager, make_room):
        make_room("Salle Calme 1")
        html = login_as(manager).get(reverse("reservations:dashboard")).content.decode()
        assert "Taux d'occupation" in html and "Salle Calme 1" in html

    def test_custom_period_and_inverted_dates(self, login_as, manager):
        response = login_as(manager).get(reverse("reservations:dashboard"), {"start": "2026-12-10", "end": "2026-12-01"})
        d = response.context["d"]
        assert (d.start.isoformat(), d.end.isoformat()) == ("2026-12-01", "2026-12-10")

    @pytest.mark.parametrize("fixture", ["front_desk", "cashier", "client_user"])
    def test_only_manager(self, request, login_as, fixture):
        assert login_as(request.getfixturevalue(fixture)).get(reverse("reservations:dashboard")).status_code == 403
