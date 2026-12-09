"""US15 – planning du jour."""
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from billing.services import record_payment
from reservations.models import Reservation
from reservations.planning import bar_position, daily_planning

PLANNING = reverse("reservations:planning")


def tomorrow():
    return timezone.localdate() + timedelta(days=1)


@pytest.mark.django_db
class TestDailyPlanning:
    def test_groups_by_room_sorted_by_hour(self, make_reservation, make_room):
        a, b = make_room("A"), make_room("B")
        late = make_reservation(room=a, hour=15)
        early = make_reservation(room=a, hour=9)
        other = make_reservation(room=b, hour=11)
        rows = {row.room.name: row.reservations for row in daily_planning(tomorrow())}
        assert rows["A"] == [early, late] and rows["B"] == [other]

    def test_other_days_and_cancelled_are_excluded(self, make_reservation, make_room):
        room = make_room("A")
        r = make_reservation(room=room)
        Reservation.objects.filter(pk=r.pk).update(status=Reservation.Status.CANCELLED)
        assert daily_planning(tomorrow())[0].reservations == []
        make_reservation(room=room, hour=14)
        assert daily_planning(timezone.localdate() + timedelta(days=2))[0].reservations == []

    def test_empty_active_rooms_are_listed(self, make_room):
        make_room("Vide")
        assert [row.room.name for row in daily_planning(tomorrow())] == ["Vide"]

    def test_bar_position_on_the_8h_22h_timeline(self, make_reservation, make_room):
        r = make_reservation(room=make_room(max_duration_hours=8), hour=15, length=7 * 60)  # 15:00–22:00
        assert bar_position(r, tomorrow()) == (50.0, 50.0)


@pytest.mark.django_db
class TestPlanningPage:
    def test_front_desk_sees_client_nature_persons_and_payment(self, login_as, front_desk, cashier, make_reservation, make_room):
        paid = make_reservation(room=make_room("A"), hour=9)
        make_reservation(room=make_room("B"), hour=9)
        record_payment(reservation=paid, method="cash", cashier=cashier)
        html = login_as(front_desk).get(PLANNING, {"date": tomorrow().isoformat()}).content.decode()
        for text in ("amel", "Tâche personnelle", "Payée", "À encaisser"):
            assert text in html
        assert "2 réservation(s)" in html

    def test_defaults_to_today_and_handles_bad_date(self, login_as, front_desk):
        response = login_as(front_desk).get(PLANNING, {"date": "pas-une-date"})
        assert response.context["day"] == timezone.localdate()

    def test_manager_can_open_the_planning(self, login_as, manager):
        assert login_as(manager).get(PLANNING).status_code == 200

    @pytest.mark.parametrize("fixture", ["client_user", "cashier"])
    def test_others_are_refused(self, request, login_as, fixture):
        assert login_as(request.getfixturevalue(fixture)).get(PLANNING).status_code == 403
