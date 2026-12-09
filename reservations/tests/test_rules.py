"""US9 / US10 – règles de réservation : chevauchement, capacité, durée, créneau passé."""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from reservations.models import Reservation
from reservations.services import (
    check_capacity,
    check_duration,
    check_no_conflict,
    check_not_in_past,
    create_reservation,
)

User = get_user_model()
PASSWORD = "calma2026!"


class CapacityRuleTests(TestCase):
    """US10 – capacité."""

    def setUp(self):
        self.room = self.make_room(capacity=4)

    def make_room(self, capacity=4):
        from decimal import Decimal

        from rooms.models import Room

        return Room.objects.create(name="Salle Calme 1", room_type=Room.Type.INDIVIDUAL, capacity=capacity,
                                   max_duration_hours=4, buffer_minutes=15,
                                   hourly_price=Decimal("8.00"), daily_price=Decimal("50.00"))

    def test_the_capacity_is_not_exceeded(self):
        check_capacity(self.room, 4)

    def test_more_people_than_the_capacity_is_refused(self):
        with self.assertRaises(ValidationError) as ctx:
            check_capacity(self.room, 5)
        self.assertIn("Capacité dépassée", ctx.exception.messages[0])

    def test_the_error_message_gives_the_room_capacity(self):
        with self.assertRaises(ValidationError) as ctx:
            check_capacity(self.room, 9)
        self.assertIn("4", ctx.exception.messages[0])


class DurationRuleTests(TestCase):
    """US10 – durée maximale."""

    def setUp(self):
        from decimal import Decimal

        from rooms.models import Room

        self.room = Room.objects.create(name="Salle Calme 1", room_type=Room.Type.INDIVIDUAL, capacity=4,
                                        max_duration_hours=3, buffer_minutes=15,
                                        hourly_price=Decimal("8.00"), daily_price=Decimal("50.00"))
        self.start = self.slot(10)

    def slot(self, hour):
        from datetime import datetime, time

        day = timezone.localdate() + timedelta(days=1)
        return timezone.make_aware(datetime.combine(day, time(hour, 0)))

    def test_a_booking_of_the_maximum_duration_is_accepted(self):
        check_duration(self.room, self.start, self.start + timedelta(hours=3))

    def test_a_longer_booking_is_refused(self):
        with self.assertRaises(ValidationError) as ctx:
            check_duration(self.room, self.start, self.start + timedelta(hours=4))
        self.assertIn("Durée trop longue", ctx.exception.messages[0])


class PastDateRuleTests(TestCase):
    """US10 – créneau dans le passé."""

    def test_a_past_start_is_refused(self):
        with self.assertRaises(ValidationError) as ctx:
            check_not_in_past(timezone.now() - timedelta(hours=1))
        self.assertIn("passé", ctx.exception.messages[0])

    def test_a_future_start_is_accepted(self):
        check_not_in_past(timezone.now() + timedelta(hours=1))


class OverlapRuleTests(TestCase):
    """US9 – pas de chevauchement."""

    def setUp(self):
        from decimal import Decimal

        from rooms.models import Room

        self.client_user = User.objects.create_user("amel", password=PASSWORD, role=User.Role.STUDENT)
        self.room = Room.objects.create(name="Salle Calme 1", room_type=Room.Type.INDIVIDUAL, capacity=4,
                                        max_duration_hours=4, buffer_minutes=15,
                                        hourly_price=Decimal("8.00"), daily_price=Decimal("50.00"))
        self.start = self.slot(10)
        self.existing = Reservation.objects.create(
            client=self.client_user, room=self.room,
            reservation_type=Reservation.Type.INDIVIDUAL_REVISION,
            start=self.start, end=self.start + timedelta(hours=2), persons=1)

    def slot(self, hour):
        from datetime import datetime, time

        day = timezone.localdate() + timedelta(days=1)
        return timezone.make_aware(datetime.combine(day, time(hour, 0)))

    def test_the_same_slot_is_refused(self):
        with self.assertRaises(ValidationError) as ctx:
            check_no_conflict(self.room, self.start + timedelta(minutes=30),
                              self.start + timedelta(hours=2, minutes=30))
        self.assertIn("Créneau déjà réservé", ctx.exception.messages[0])

    def test_a_slot_starting_exactly_after_the_buffer_is_accepted(self):
        # the first booking ends at 12:00 and the buffer is 15 min: a new booking
        # starting at 12:15 is accepted (criterion "commence exactement à la fin
        # d'une autre, battement compris")
        check_no_conflict(self.room, self.start + timedelta(hours=2, minutes=15),
                          self.start + timedelta(hours=3, minutes=15))

    def test_a_slot_far_enough_later_is_accepted(self):
        check_no_conflict(self.room, self.start + timedelta(hours=3),
                          self.start + timedelta(hours=4))

    def test_a_cancelled_reservation_does_not_block_the_slot(self):
        self.existing.status = Reservation.Status.CANCELLED
        self.existing.save(update_fields=["status"])
        check_no_conflict(self.room, self.start, self.start + timedelta(hours=1))

    def test_creating_a_reservation_on_a_booked_slot_is_refused(self):
        with self.assertRaises(ValidationError):
            create_reservation(client=self.client_user, room=self.room,
                               start=self.start + timedelta(minutes=30),
                               end=self.start + timedelta(hours=3),
                               persons=1, reservation_type=Reservation.Type.INDIVIDUAL_REVISION)
        self.assertEqual(Reservation.objects.count(), 1)

    def test_a_slot_starting_too_soon_after_the_other_one_is_refused(self):
        # the first booking ends at 12:00 and the buffer is 15 min: a new booking
        # starting at 12:05 leaves only 5 min of buffer and must be refused
        with self.assertRaises(ValidationError) as ctx:
            check_no_conflict(self.room, self.start + timedelta(hours=2, minutes=5),
                              self.start + timedelta(hours=3, minutes=5))
        self.assertIn("battement", ctx.exception.messages[0])

    def test_a_slot_leaving_exactly_the_buffer_is_accepted(self):
        # 10:00–12:00 then 12:15–13:15: exactly 15 min of buffer, accepted
        check_no_conflict(self.room, self.start + timedelta(hours=2, minutes=15),
                          self.start + timedelta(hours=3, minutes=15))

    def test_creating_a_reservation_too_soon_after_another_one_is_refused(self):
        with self.assertRaises(ValidationError):
            create_reservation(client=self.client_user, room=self.room,
                               start=self.start + timedelta(hours=2, minutes=5),
                               end=self.start + timedelta(hours=3, minutes=5),
                               persons=1, reservation_type=Reservation.Type.INDIVIDUAL_REVISION)
        self.assertEqual(Reservation.objects.count(), 1)
