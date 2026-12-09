import pytest

from accounts.models import User

PASSWORD = "Calma-Test-2026"


@pytest.fixture
def make_user(db):
    def _make(username="client", role=User.Role.STUDENT, **extra):
        return User.objects.create_user(username, email=f"{username}@calma.tn", password=PASSWORD, role=role, **extra)
    return _make


@pytest.fixture
def client_user(make_user):
    return make_user("amel", User.Role.STUDENT)


@pytest.fixture
def manager(make_user):
    return make_user("gerant", User.Role.MANAGER)


@pytest.fixture
def front_desk(make_user):
    return make_user("accueil", User.Role.FRONT_DESK)


@pytest.fixture
def cashier(make_user):
    return make_user("caisse", User.Role.CASHIER)


@pytest.fixture
def login_as(client):
    def _login(user):
        client.force_login(user)
        return client
    return _login


@pytest.fixture
def make_room(db):
    from decimal import Decimal

    from rooms.models import Room

    def _make(name="Salle Calme 1", room_type=Room.Type.INDIVIDUAL, capacity=4, **extra):
        defaults = {"max_duration_hours": 4, "buffer_minutes": 15,
                    "hourly_price": Decimal("8.00"), "daily_price": Decimal("50.00")}
        defaults.update(extra)
        return Room.objects.create(name=name, room_type=room_type, capacity=capacity, **defaults)
    return _make


@pytest.fixture
def slot():
    """slot(hour, minutes_long=60, days=1) -> (start, end) aware datetimes, `days` from today."""
    from datetime import datetime, timedelta, time

    from django.utils import timezone

    def _slot(hour=10, minute=0, length=60, days=1):
        day = timezone.localdate() + timedelta(days=days)
        start = timezone.make_aware(datetime.combine(day, time(hour, minute)))
        return start, start + timedelta(minutes=length)
    return _slot


@pytest.fixture
def make_reservation(db, client_user, make_room, slot):
    """A confirmed reservation tomorrow, priced by the booking service."""
    from reservations.models import Reservation
    from reservations.services import create_reservation

    def _make(client=None, room=None, hour=10, length=120, **extra):
        start, end = slot(hour, length=length)
        data = {"persons": 1, "reservation_type": Reservation.Type.PERSONAL_TASK}
        data.update(extra)
        return create_reservation(client=client or client_user, room=room or make_room(), start=start, end=end, **data)
    return _make
