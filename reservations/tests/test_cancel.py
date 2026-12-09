"""US16 – annuler une réservation."""
from datetime import timedelta

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone

from billing.services import record_payment
from reservations.models import Reservation
from reservations.services import can_cancel, cancel_reservation, check_no_conflict


@pytest.mark.django_db
class TestCancel:
    def test_client_cancels_and_slot_is_free_again(self, login_as, client_user, make_reservation):
        r = make_reservation()
        response = login_as(client_user).post(reverse("reservations:cancel", args=[r.pk]), follow=True)
        r.refresh_from_db()
        assert r.status == Reservation.Status.CANCELLED
        assert "de nouveau disponible" in response.content.decode()
        check_no_conflict(r.room, r.start, r.end)  # no ValidationError

    def test_paid_reservation_cannot_be_cancelled(self, client_user, cashier, make_reservation):
        r = make_reservation()
        record_payment(reservation=r, method="cash", cashier=cashier)
        r.refresh_from_db()
        assert not can_cancel(r)
        with pytest.raises(ValidationError, match="ne peut plus"):
            cancel_reservation(r, by=client_user)

    def test_started_reservation_cannot_be_cancelled(self, make_reservation):
        r = make_reservation()
        assert not can_cancel(r, now=r.start + timedelta(minutes=1))

    def test_cancel_twice_is_refused(self, client_user, make_reservation):
        r = make_reservation()
        cancel_reservation(r, by=client_user)
        with pytest.raises(ValidationError):
            cancel_reservation(r, by=client_user)

    def test_other_client_cannot_cancel(self, login_as, make_user, make_reservation):
        r = make_reservation()
        response = login_as(make_user("omar")).post(reverse("reservations:cancel", args=[r.pk]))
        assert response.status_code == 404
        r.refresh_from_db()
        assert r.status == Reservation.Status.CONFIRMED

    def test_cancel_requires_post(self, login_as, client_user, make_reservation):
        r = make_reservation()
        assert login_as(client_user).get(reverse("reservations:cancel", args=[r.pk])).status_code == 405

    def test_button_only_when_cancellable(self, login_as, client_user, make_reservation):
        r = make_reservation()
        client = login_as(client_user)
        assert "Annuler la réservation" in client.get(reverse("reservations:detail", args=[r.pk])).content.decode()
        Reservation.objects.filter(pk=r.pk).update(start=timezone.now() - timedelta(hours=1))
        assert "Annuler la réservation" not in client.get(reverse("reservations:detail", args=[r.pk])).content.decode()
