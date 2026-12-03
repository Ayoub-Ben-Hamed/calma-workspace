"""US7 – rechercher une salle disponible."""
from datetime import datetime, time, timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from rooms.models import Room


def make_room(name="Salle Calme 1", capacity=4, is_active=True, room_type=Room.Type.INDIVIDUAL):
    return Room.objects.create(
        name=name, room_type=room_type, capacity=capacity, is_active=is_active,
        max_duration_hours=4, buffer_minutes=15,
        hourly_price=Decimal("8.00"), daily_price=Decimal("50.00"),
    )


class AvailabilitySearchFormTests(TestCase):
    """Validation du formulaire de recherche."""

    def setUp(self):
        self.tomorrow = timezone.localdate() + timedelta(days=1)

    def payload(self, **overrides):
        data = {"date": self.tomorrow.isoformat(), "start_time": "10:00",
                "end_time": "12:00", "persons": 2}
        data.update(overrides)
        return data

    def test_the_end_must_be_after_the_start(self):
        response = self.client.get(reverse("rooms:search"), self.payload(end_time="09:00"))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors)

    def test_the_date_cannot_be_in_the_past(self):
        yesterday = timezone.localdate() - timedelta(days=1)
        response = self.client.get(reverse("rooms:search"), self.payload(date=yesterday.isoformat()))
        self.assertEqual(response.status_code, 200)
        self.assertIn("date", response.context["form"].errors)

    def test_a_valid_search_returns_the_results(self):
        make_room("Salle Calme 1", capacity=4)
        response = self.client.get(reverse("rooms:search"), self.payload())
        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(response.context["results"])
        self.assertEqual(len(response.context["results"]), 1)


class AvailableRoomsTests(TestCase):
    """Service available_rooms()."""

    def setUp(self):
        self.day = timezone.localdate() + timedelta(days=1)
        self.start = timezone.make_aware(datetime.combine(self.day, time(10, 0)))
        self.end = self.start + timedelta(hours=2)

    def test_only_active_rooms_are_listed(self):
        make_room("Salle Calme 1", is_active=True)
        make_room("Salle Calme 2", is_active=False)
        response = self.client.get(reverse("rooms:search"), {
            "date": self.day.isoformat(), "start_time": "10:00", "end_time": "12:00", "persons": 1})
        names = [r.name for r in response.context["results"]]
        self.assertIn("Salle Calme 1", names)
        self.assertNotIn("Salle Calme 2", names)

    def test_the_room_must_have_enough_capacity(self):
        make_room("Salle Calme 1", capacity=1)
        make_room("Salle Groupe A", capacity=6)
        response = self.client.get(reverse("rooms:search"), {
            "date": self.day.isoformat(), "start_time": "10:00", "end_time": "12:00", "persons": 4})
        names = [r.name for r in response.context["results"]]
        self.assertNotIn("Salle Calme 1", names)
        self.assertIn("Salle Groupe A", names)

    def test_the_message_is_shown_when_no_room_matches(self):
        make_room("Salle Calme 1", capacity=1)
        response = self.client.get(reverse("rooms:search"), {
            "date": self.day.isoformat(), "start_time": "10:00", "end_time": "12:00", "persons": 30})
        self.assertEqual(response.context["results"], [])
        self.assertContains(response, "Aucune salle disponible")

    def test_a_room_already_booked_on_the_slot_is_not_listed(self):
        from django.contrib.auth import get_user_model

        from reservations.models import Reservation

        room = make_room("Salle Calme 1", capacity=4)
        other = make_room("Salle Calme 2", capacity=4)
        client_user = get_user_model().objects.create_user("amel", password="calma2026!")
        Reservation.objects.create(
            client=client_user, room=room, reservation_type=Reservation.Type.INDIVIDUAL_REVISION,
            start=self.start, end=self.end, persons=1)

        response = self.client.get(reverse("rooms:search"), {
            "date": self.day.isoformat(), "start_time": "10:00", "end_time": "12:00", "persons": 1})
        names = [r.name for r in response.context["results"]]
        self.assertNotIn("Salle Calme 1", names)
        self.assertIn("Salle Calme 2", names)


class SeedDemoTests(TestCase):
    """La commande seed_demo doit être idempotente."""

    def test_seed_demo_creates_the_users_and_the_rooms(self):
        from django.core.management import call_command

        call_command("seed_demo", verbosity=0)
        self.assertTrue(Room.objects.filter(name="Salle Calme 1").exists())

        # idempotent: running it twice does not duplicate anything
        call_command("seed_demo", verbosity=0)
        self.assertEqual(Room.objects.count(), 6)

    # TODO #13 : le cas « une salle déjà réservée sur le créneau n'est pas listée »
    # est maintenant couvert par AvailableRoomsTests (US9/US10).
