"""US8 – réserver une salle seul ou en groupe."""
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from reservations.models import Reservation
from reservations.services import check_type_rules, create_reservation
from rooms.models import Room

User = get_user_model()
PASSWORD = "calma2026!"


def make_room(name, room_type, capacity):
    from decimal import Decimal

    return Room.objects.create(name=name, room_type=room_type, capacity=capacity,
                               hourly_price=Decimal("8.00"), daily_price=Decimal("50.00"))


class TypeRulesTests(TestCase):
    """Règles nature / type de salle / nombre de personnes."""

    def setUp(self):
        self.individual = make_room("Salle Calme 1", Room.Type.INDIVIDUAL, 1)
        self.group = make_room("Salle Groupe A", Room.Type.GROUP, 6)
        self.meeting = make_room("Salle Réunion", Room.Type.MEETING, 10)
        self.training = make_room("Salle Formation", Room.Type.TRAINING, 20)

    def test_an_individual_nature_means_exactly_one_person(self):
        with self.assertRaises(ValidationError):
            check_type_rules(self.individual, Reservation.Type.INDIVIDUAL_REVISION, 2)

    def test_a_group_nature_needs_at_least_two_people(self):
        with self.assertRaises(ValidationError):
            check_type_rules(self.group, Reservation.Type.GROUP_REVISION, 1)

    def test_an_individual_nature_in_an_individual_room_is_accepted(self):
        check_type_rules(self.individual, Reservation.Type.INDIVIDUAL_REVISION, 1)

    def test_a_group_revision_needs_a_group_or_meeting_room(self):
        with self.assertRaises(ValidationError):
            check_type_rules(self.individual, Reservation.Type.GROUP_REVISION, 3)

    def test_a_meeting_needs_a_meeting_or_group_room(self):
        with self.assertRaises(ValidationError):
            check_type_rules(self.training, Reservation.Type.MEETING, 3)

    def test_a_group_training_only_happens_in_a_training_room(self):
        with self.assertRaises(ValidationError):
            check_type_rules(self.group, Reservation.Type.GROUP_TRAINING, 3)

    def test_the_error_message_names_the_room_and_the_nature(self):
        with self.assertRaises(ValidationError) as ctx:
            check_type_rules(self.individual, Reservation.Type.GROUP_REVISION, 3)
        self.assertIn("Salle Calme 1", ctx.exception.messages[0])
        self.assertIn("Révision en groupe", ctx.exception.messages[0])


class CreateReservationTests(TestCase):
    """Création d'une réservation."""

    def setUp(self):
        self.client_user = User.objects.create_user("amel", password=PASSWORD, role=User.Role.STUDENT)
        self.room = make_room("Salle Calme 1", Room.Type.INDIVIDUAL, 1)
        self.start = self.tomorrow(10, 0)
        self.end = self.tomorrow(12, 0)

    def tomorrow(self, hour, minute):
        from datetime import datetime, time, timedelta

        from django.utils import timezone

        day = timezone.localdate() + timedelta(days=1)
        return timezone.make_aware(datetime.combine(day, time(hour, minute)))

    def test_a_client_books_a_room_alone(self):
        reservation = create_reservation(
            client=self.client_user, room=self.room, start=self.start, end=self.end,
            persons=1, reservation_type=Reservation.Type.INDIVIDUAL_REVISION)
        self.assertEqual(reservation.status, Reservation.Status.CONFIRMED)
        self.assertEqual(reservation.client, self.client_user)
        self.assertEqual(reservation.persons, 1)
        self.assertFalse(reservation.is_group)

    def test_a_client_books_a_room_for_a_group_and_lists_the_participants(self):
        group_room = make_room("Salle Groupe A", Room.Type.GROUP, 6)
        reservation = create_reservation(
            client=self.client_user, room=group_room, start=self.start, end=self.end,
            persons=3, reservation_type=Reservation.Type.GROUP_REVISION, participants="Sana\nOmar")
        self.assertTrue(reservation.is_group)
        self.assertEqual(reservation.participants, "Sana\nOmar")

    def test_the_rules_are_checked_before_the_reservation_is_stored(self):
        with self.assertRaises(ValidationError):
            create_reservation(
                client=self.client_user, room=self.room, start=self.start, end=self.end,
                persons=4, reservation_type=Reservation.Type.INDIVIDUAL_REVISION)
        self.assertEqual(Reservation.objects.count(), 0)


class BookingViewTests(TestCase):
    """Les vues de réservation."""

    def setUp(self):
        self.client_user = User.objects.create_user("amel", password=PASSWORD, role=User.Role.STUDENT)
        self.manager = User.objects.create_user("gerant", password=PASSWORD, role=User.Role.MANAGER)
        self.room = make_room("Salle Calme 1", Room.Type.INDIVIDUAL, 1)

    def payload(self, **overrides):
        from datetime import timedelta

        from django.utils import timezone

        day = timezone.localdate() + timedelta(days=1)
        data = {"room": self.room.pk, "reservation_type": Reservation.Type.INDIVIDUAL_REVISION,
                "date": day.isoformat(), "start_time": "10:00", "end_time": "12:00",
                "persons": 1, "participants": "", "confirm": "1"}
        data.update(overrides)
        return data

    def test_a_client_books_through_the_form(self):
        self.client.force_login(self.client_user)
        response = self.client.post(reverse("reservations:create"), self.payload())
        self.assertEqual(response.status_code, 302)
        reservation = Reservation.objects.get()
        self.assertEqual(reservation.room, self.room)
        self.assertEqual(reservation.client, self.client_user)

    def test_the_form_is_prefilled_from_the_search_page(self):
        self.client.force_login(self.client_user)
        response = self.client.get(reverse("reservations:create"),
                                  {"room": self.room.pk, "date": "2026-12-20", "start_time": "09:00",
                                   "end_time": "11:00", "persons": 1})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["form"].initial["start_time"], "09:00")

    def test_the_rule_error_is_displayed_in_the_form(self):
        self.client.force_login(self.client_user)
        response = self.client.post(reverse("reservations:create"), self.payload(persons=5))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors)
        self.assertEqual(Reservation.objects.count(), 0)

    def test_a_staff_member_cannot_book(self):
        self.client.force_login(self.manager)
        response = self.client.get(reverse("reservations:create"))
        self.assertEqual(response.status_code, 403)

    def test_an_anonymous_visitor_is_sent_to_the_login_page(self):
        response = self.client.get(reverse("reservations:create"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response["Location"])

    def test_a_client_only_sees_their_own_reservation(self):
        self.client.force_login(self.client_user)
        mine = Reservation.objects.create(
            client=self.client_user, room=self.room, reservation_type=Reservation.Type.INDIVIDUAL_REVISION,
            start=self.tomorrow(10), end=self.tomorrow(12), persons=1)
        other = Reservation.objects.create(
            client=self.manager, room=self.room, reservation_type=Reservation.Type.INDIVIDUAL_REVISION,
            start=self.tomorrow(14), end=self.tomorrow(16), persons=1)
        self.assertEqual(self.client.get(reverse("reservations:detail", args=[mine.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse("reservations:detail", args=[other.pk])).status_code, 404)

    def test_after_confirmation_the_reservation_appears_in_my_reservations(self):
        self.client.force_login(self.client_user)
        self.client.post(reverse("reservations:create"), self.payload())
        reservation = Reservation.objects.get()
        response = self.client.get(reverse("reservations:mine"))
        self.assertIn(reservation, list(response.context["upcoming"]))
        self.assertContains(response, "Salle Calme 1")

    def tomorrow(self, hour):
        from datetime import datetime, time, timedelta

        from django.utils import timezone

        day = timezone.localdate() + timedelta(days=1)
        return timezone.make_aware(datetime.combine(day, time(hour, 0)))
