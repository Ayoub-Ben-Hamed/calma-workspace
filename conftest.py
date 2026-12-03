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
