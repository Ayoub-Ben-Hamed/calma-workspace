"""US19 – notifications."""
import pytest
from django.urls import reverse

from billing.services import record_payment
from reservations.services import cancel_reservation


@pytest.mark.django_db
class TestNotifications:
    def test_confirmation_cancel_and_payment_create_notifications(self, client_user, cashier, make_reservation, make_room):
        r = make_reservation()
        cancel_reservation(r, by=client_user)
        p = record_payment(reservation=make_reservation(room=make_room("B")), method="cash", cashier=cashier)
        messages = [n.message for n in client_user.notifications.order_by("pk")]
        assert messages[0].startswith("Réservation confirmée : Salle Calme 1")
        assert messages[1].startswith("Réservation annulée")
        assert messages[-1] == f"Paiement reçu ({p.amount:.2f} DT) – reçu {p.receipt_number}.".replace(".", ",", 1)

    def test_unread_counter_in_menu_then_marked_read(self, login_as, client_user, make_reservation):
        make_reservation()
        client = login_as(client_user)
        assert client.get("/").context["unread_notifications"] == 1
        html = client.get(reverse("notifications:list")).content.decode()
        assert "Réservation confirmée" in html
        assert client.get("/").context["unread_notifications"] == 0

    def test_only_my_notifications(self, login_as, make_user, make_reservation):
        make_reservation()
        response = login_as(make_user("omar")).get(reverse("notifications:list"))
        assert response.context["items"] == []

    def test_anonymous_has_no_counter(self, client):
        assert "unread_notifications" not in client.get("/").context
