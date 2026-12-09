"""US11 – consulter mes réservations."""
from datetime import datetime, time, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from reservations.models import Reservation
from rooms.models import Room

User = get_user_model()
PASSWORD = "calma2026!"


class MyReservationsTests(TestCase):
    def setUp(self):
        self.client_user = User.objects.create_user("amel", password=PASSWORD, role=User.Role.STUDENT)
        self.other_user = User.objects.create_user("nour", password=PASSWORD, role=User.Role.DEVELOPER)
        self.room = Room.objects.create(name="Salle Calme 1", room_type=Room.Type.INDIVIDUAL, capacity=4,
                                        max_duration_hours=4, buffer_minutes=15,
                                        hourly_price=Decimal("8.00"), daily_price=Decimal("50.00"))
        self.client.force_login(self.client_user)

    def slot(self, day_offset, hour):
        day = timezone.localdate() + timedelta(days=day_offset)
        return timezone.make_aware(datetime.combine(day, time(hour, 0)))

    def book(self, client, day_offset, hour, length=2):
        start = self.slot(day_offset, hour)
        return Reservation.objects.create(
            client=client, room=self.room, reservation_type=Reservation.Type.INDIVIDUAL_REVISION,
            start=start, end=start + timedelta(hours=length), persons=1)

    def test_the_page_lists_the_reservations_of_the_logged_in_client(self):
        mine = self.book(self.client_user, 1, 10)
        self.book(self.other_user, 1, 14)

        response = self.client.get(reverse("reservations:mine"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Salle Calme 1")
        self.assertIn(mine, list(response.context["upcoming"]))
        self.assertNotIn(self.book(self.other_user, 2, 9), list(response.context["upcoming"]))

    def test_the_upcoming_and_past_reservations_are_separated(self):
        upcoming = self.book(self.client_user, 1, 10)
        past = self.book(self.client_user, -3, 10)

        response = self.client.get(reverse("reservations:mine"))
        self.assertIn(upcoming, list(response.context["upcoming"]))
        self.assertNotIn(past, list(response.context["upcoming"]))
        self.assertIn(past, list(response.context["past"]))
        self.assertNotIn(upcoming, list(response.context["past"]))

    def test_an_empty_message_is_shown_when_there_is_nothing(self):
        response = self.client.get(reverse("reservations:mine"))
        self.assertContains(response, "Aucune réservation à venir.")

    def test_a_staff_member_does_not_have_this_page(self):
        manager = User.objects.create_user("gerant", password=PASSWORD, role=User.Role.MANAGER)
        self.client.force_login(manager)
        self.assertEqual(self.client.get(reverse("reservations:mine")).status_code, 403)

    def test_an_anonymous_visitor_is_sent_to_the_login_page(self):
        self.client.logout()
        response = self.client.get(reverse("reservations:mine"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response["Location"])

    def test_each_row_shows_the_room_the_nature_the_slot_the_persons_and_the_status(self):
        self.book(self.client_user, 1, 10)
        response = self.client.get(reverse("reservations:mine"))
        self.assertContains(response, "Salle Calme 1")
        self.assertContains(response, "Révision individuelle")
        self.assertContains(response, "10:00 – 12:00")
        self.assertContains(response, "<td>1</td>", html=True)
        self.assertContains(response, "Confirmée")
