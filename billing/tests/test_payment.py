"""US13 (enregistrer un paiement) et US14 (reçu)."""
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse

from billing.models import Payment
from billing.services import next_receipt_number, record_payment
from reservations.models import Reservation


@pytest.mark.django_db
class TestRecordPayment:  # US13
    def test_payment_uses_the_reservation_price(self, make_reservation, cashier):
        r = make_reservation()  # 2 h × 8 DT
        p = record_payment(reservation=r, method=Payment.Method.CASH, cashier=cashier)
        assert p.amount == Decimal("16.00") == r.price
        assert p.method == "cash" and p.cashier == cashier

    def test_cannot_pay_twice(self, make_reservation, cashier):
        r = make_reservation()
        record_payment(reservation=r, method="cash", cashier=cashier)
        with pytest.raises(ValidationError, match="déjà payée"):
            record_payment(reservation=r, method="card", cashier=cashier)
        assert Payment.objects.count() == 1

    def test_cancelled_reservation_cannot_be_paid(self, make_reservation, cashier):
        r = make_reservation()
        Reservation.objects.filter(pk=r.pk).update(status=Reservation.Status.CANCELLED)
        with pytest.raises(ValidationError, match="confirmée"):
            record_payment(reservation=r, method="cash", cashier=cashier)

    def test_cashier_collects_through_the_page(self, login_as, cashier, make_reservation):
        r = make_reservation()
        response = login_as(cashier).post(reverse("billing:collect", args=[r.pk]), {"method": "card"})
        p = Payment.objects.get()
        assert response.url == reverse("billing:receipt", args=[p.pk])

    def test_list_shows_unpaid_and_hides_paid(self, login_as, cashier, make_reservation, make_room):
        paid = make_reservation(room=make_room("Payée"))
        unpaid = make_reservation(room=make_room("Impayée"))
        record_payment(reservation=paid, method="cash", cashier=cashier)
        response = login_as(cashier).get(reverse("billing:to_collect"))
        assert list(response.context["unpaid"]) == [unpaid]

    def test_search_by_client(self, login_as, cashier, make_reservation, make_user):
        make_reservation(client=make_user("omar"))
        response = login_as(cashier).get(reverse("billing:to_collect"), {"q": "oma"})
        assert len(response.context["unpaid"]) == 1

    @pytest.mark.parametrize("fixture", ["client_user", "front_desk"])
    def test_only_cashier_or_manager_can_collect(self, request, login_as, make_reservation, fixture):
        r = make_reservation()
        client = login_as(request.getfixturevalue(fixture))
        assert client.post(reverse("billing:collect", args=[r.pk]), {"method": "cash"}).status_code == 403

    def test_manager_can_collect(self, login_as, manager, make_reservation):
        r = make_reservation()
        login_as(manager).post(reverse("billing:collect", args=[r.pk]), {"method": "cash"})
        assert Payment.objects.filter(reservation=r).exists()


@pytest.mark.django_db
class TestReceipt:  # US14
    def test_receipt_numbers_are_sequential_per_year(self, make_reservation, make_room, cashier):
        first = record_payment(reservation=make_reservation(room=make_room("A")), method="cash", cashier=cashier)
        second = record_payment(reservation=make_reservation(room=make_room("B")), method="cash", cashier=cashier)
        year = first.paid_at.year
        assert first.receipt_number == f"RC-{year}-00001"
        assert second.receipt_number == f"RC-{year}-00002"
        assert next_receipt_number(2099) == "RC-2099-00001"

    def test_receipt_page_shows_all_details(self, login_as, cashier, make_reservation):
        p = record_payment(reservation=make_reservation(), method="card", cashier=cashier)
        html = login_as(cashier).get(reverse("billing:receipt", args=[p.pk])).content.decode()
        for text in (p.receipt_number, "amel", "Salle Calme 1", "16,00 DT", "Carte bancaire"):
            assert text in html

    def test_pdf_is_generated(self, login_as, cashier, make_reservation):
        p = record_payment(reservation=make_reservation(), method="cash", cashier=cashier)
        response = login_as(cashier).get(reverse("billing:receipt_pdf", args=[p.pk]))
        assert response["Content-Type"] == "application/pdf"
        assert response.content.startswith(b"%PDF")

    def test_client_sees_own_receipt_only(self, login_as, cashier, make_reservation, make_user, client_user, client):
        p = record_payment(reservation=make_reservation(), method="cash", cashier=cashier)
        assert login_as(client_user).get(reverse("billing:receipt", args=[p.pk])).status_code == 200
        client.logout()
        assert login_as(make_user("omar")).get(reverse("billing:receipt_pdf", args=[p.pk])).status_code == 404

    def test_reservation_page_links_to_receipt(self, login_as, cashier, make_reservation, client_user):
        r = make_reservation()
        p = record_payment(reservation=r, method="cash", cashier=cashier)
        html = login_as(client_user).get(reverse("reservations:detail", args=[r.pk])).content.decode()
        assert p.receipt_number in html
