"""US4 / US5 / US6 – création, modification, désactivation, règles et tarifs d'une salle."""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from rooms.models import Equipment, Room

User = get_user_model()
PASSWORD = "calma2026!"


def room_payload(**overrides):
    payload = {
        "name": "Salle Calme 1",
        "room_type": Room.Type.INDIVIDUAL,
        "capacity": 4,
        "description": "Salle individuelle calme",
        "max_duration_hours": 4,
        "buffer_minutes": 10,
        "hourly_price": "6.00",
        "daily_price": "35.00",
        "is_active": True,
        "equipment": [],
        "new_equipment": "Wi-Fi, Lampe de bureau",
    }
    payload.update(overrides)
    return payload


class RoomCreationTests(TestCase):
    """US4 – créer une salle."""

    def setUp(self):
        self.manager = User.objects.create_user("gerant", password=PASSWORD, role=User.Role.MANAGER)

    def test_the_manager_creates_a_room(self):
        self.client.force_login(self.manager)
        response = self.client.post(reverse("rooms:create"), room_payload())
        self.assertRedirects(response, reverse("rooms:list"))

        room = Room.objects.get(name="Salle Calme 1")
        self.assertEqual(room.capacity, 4)
        self.assertEqual(room.room_type, Room.Type.INDIVIDUAL)
        self.assertEqual(room.hourly_price, Decimal("6.00"))

    def test_the_new_room_appears_in_the_list(self):
        self.client.force_login(self.manager)
        Room.objects.create(name="Salle Calme 1", room_type=Room.Type.INDIVIDUAL, capacity=2,
                            hourly_price=Decimal("6.00"), daily_price=Decimal("35.00"))
        response = self.client.get(reverse("rooms:list"))
        self.assertContains(response, "Salle Calme 1")

    def test_the_room_name_must_be_unique(self):
        self.client.force_login(self.manager)
        Room.objects.create(name="Salle Calme 1", room_type=Room.Type.INDIVIDUAL, capacity=2,
                            hourly_price=Decimal("6.00"), daily_price=Decimal("35.00"))
        response = self.client.post(reverse("rooms:create"), room_payload())
        self.assertEqual(response.status_code, 200)
        self.assertIn("name", response.context["form"].errors)
        self.assertEqual(Room.objects.count(), 1)

    def test_the_capacity_must_be_at_least_one(self):
        self.client.force_login(self.manager)
        response = self.client.post(reverse("rooms:create"), room_payload(capacity=0))
        self.assertEqual(response.status_code, 200)
        self.assertIn("capacity", response.context["form"].errors)

    def test_a_client_cannot_open_the_creation_form(self):
        client_user = User.objects.create_user("amel", password=PASSWORD, role=User.Role.STUDENT)
        self.client.force_login(client_user)
        self.assertEqual(self.client.get(reverse("rooms:create")).status_code, 403)

    def test_new_equipment_names_are_created(self):
        self.client.force_login(self.manager)
        self.client.post(reverse("rooms:create"), room_payload())
        room = Room.objects.get(name="Salle Calme 1")
        self.assertEqual(
            sorted(room.equipment.values_list("name", flat=True)),
            ["Lampe de bureau", "Wi-Fi"],
        )
        self.assertTrue(Equipment.objects.filter(name="Wi-Fi").exists())


class RoomUpdateTests(TestCase):
    """US5 – modifier ou désactiver une salle."""

    def setUp(self):
        self.manager = User.objects.create_user("gerant", password=PASSWORD, role=User.Role.MANAGER)
        self.room = Room.objects.create(name="Salle Calme 1", room_type=Room.Type.INDIVIDUAL, capacity=2,
                                        hourly_price=Decimal("6.00"), daily_price=Decimal("35.00"))
        self.client.force_login(self.manager)

    def test_the_manager_edits_a_room(self):
        response = self.client.post(reverse("rooms:update", args=[self.room.pk]),
                                    room_payload(name="Salle Calme 1", capacity=6))
        self.assertRedirects(response, reverse("rooms:list"))
        self.room.refresh_from_db()
        self.assertEqual(self.room.capacity, 6)

    def test_the_manager_deactivates_a_room(self):
        response = self.client.post(reverse("rooms:toggle", args=[self.room.pk]))
        self.assertRedirects(response, reverse("rooms:list"))
        self.room.refresh_from_db()
        self.assertFalse(self.room.is_active)

    def test_a_deactivated_room_can_be_reactivated(self):
        self.client.post(reverse("rooms:toggle", args=[self.room.pk]))
        self.client.post(reverse("rooms:toggle", args=[self.room.pk]))
        self.room.refresh_from_db()
        self.assertTrue(self.room.is_active)

    def test_the_toggle_action_only_accepts_a_post(self):
        response = self.client.get(reverse("rooms:toggle", args=[self.room.pk]))
        self.assertEqual(response.status_code, 405)
        self.room.refresh_from_db()
        self.assertTrue(self.room.is_active)


class RoomRulesTests(TestCase):
    """US6 – règles et tarifs d'une salle."""

    def setUp(self):
        self.manager = User.objects.create_user("gerant", password=PASSWORD, role=User.Role.MANAGER)
        self.room = Room.objects.create(name="Salle Calme 1", room_type=Room.Type.INDIVIDUAL, capacity=2,
                                        hourly_price=Decimal("6.00"), daily_price=Decimal("35.00"))
        self.client.force_login(self.manager)

    def test_the_rules_and_prices_are_displayed_on_the_room_sheet(self):
        response = self.client.get(reverse("rooms:detail", args=[self.room.pk]))
        self.assertContains(response, "Durée maximale")
        self.assertContains(response, "Temps de battement")
        self.assertContains(response, "6,00")
        self.assertContains(response, "35,00")

    def test_the_max_duration_must_be_strictly_positive(self):
        response = self.client.post(reverse("rooms:update", args=[self.room.pk]),
                                    room_payload(max_duration_hours=0))
        self.assertEqual(response.status_code, 200)
        self.assertIn("max_duration_hours", response.context["form"].errors)

    def test_the_prices_cannot_be_negative(self):
        response = self.client.post(reverse("rooms:update", args=[self.room.pk]),
                                    room_payload(hourly_price="-1.00"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("hourly_price", response.context["form"].errors)

    def test_a_buffer_of_zero_minutes_is_accepted(self):
        response = self.client.post(reverse("rooms:update", args=[self.room.pk]),
                                    room_payload(buffer_minutes=0))
        self.assertEqual(response.status_code, 302)
        self.room.refresh_from_db()
        self.assertEqual(self.room.buffer_minutes, 0)

    def test_the_buffer_cannot_be_negative(self):
        response = self.client.post(reverse("rooms:update", args=[self.room.pk]),
                                    room_payload(buffer_minutes=-5))
        self.assertEqual(response.status_code, 200)
        self.assertIn("buffer_minutes", response.context["form"].errors)
