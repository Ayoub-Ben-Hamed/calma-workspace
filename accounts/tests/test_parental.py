"""US18 – autorisation parentale pour les élèves mineurs."""
from datetime import date, timedelta

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone

from accounts.models import User


def years_ago(n, days=0):
    today = date.today()
    return today.replace(year=today.year - n) - timedelta(days=days)


@pytest.fixture
def pupil(make_user):
    return make_user("yassine", User.Role.PUPIL, birth_date=years_ago(15), parent_name="Mme Masmoudi", parent_phone="22 000 000")


class TestMinorRule:
    def test_pupil_under_18_is_minor(self):
        assert User(role=User.Role.PUPIL, birth_date=years_ago(17)).is_minor

    def test_pupil_turning_18_today_is_adult(self):
        assert not User(role=User.Role.PUPIL, birth_date=years_ago(18)).is_minor

    def test_pupil_without_birth_date_is_treated_as_minor(self):
        assert User(role=User.Role.PUPIL).is_minor

    def test_other_profiles_are_never_minor(self):
        assert not User(role=User.Role.STUDENT, birth_date=years_ago(16)).is_minor


@pytest.mark.django_db
class TestBookingNeedsAuthorization:
    def test_minor_without_authorization_cannot_book(self, pupil, make_reservation):
        with pytest.raises(ValidationError, match="Autorisation parentale requise"):
            make_reservation(client=pupil)

    def test_minor_with_validated_authorization_can_book(self, pupil, front_desk, make_reservation):
        pupil.parental_authorization_at = timezone.now()
        pupil.parental_authorization_by = front_desk
        pupil.save()
        assert make_reservation(client=pupil).client == pupil

    def test_adult_pupil_books_without_authorization(self, make_user, make_reservation):
        adult = make_user("rim", User.Role.PUPIL, birth_date=years_ago(19))
        assert make_reservation(client=adult).client == adult


@pytest.mark.django_db
class TestFrontDeskValidation:
    def test_front_desk_sees_pending_and_validates(self, login_as, front_desk, pupil):
        client = login_as(front_desk)
        assert pupil in client.get(reverse("accounts:authorizations")).context["pending"]
        client.post(reverse("accounts:validate_authorization", args=[pupil.pk]))
        pupil.refresh_from_db()
        assert pupil.parental_authorization_at is not None and pupil.parental_authorization_by == front_desk
        assert not pupil.needs_parental_authorization

    @pytest.mark.parametrize("fixture", ["client_user", "cashier"])
    def test_others_cannot_validate(self, request, login_as, pupil, fixture):
        response = login_as(request.getfixturevalue(fixture)).post(reverse("accounts:validate_authorization", args=[pupil.pk]))
        assert response.status_code == 403


@pytest.mark.django_db
class TestSignUpOfPupils:
    def data(self, **kw):
        d = {"username": "lina", "email": "lina@calma.tn", "role": "pupil",
             "password1": "Tr3s-Secret-Pass", "password2": "Tr3s-Secret-Pass",
             "birth_date": years_ago(15).isoformat(), "parent_name": "M. Ali", "parent_phone": "55 111 222"}
        d.update(kw)
        return d

    def test_minor_pupil_must_give_parent_details(self, client):
        response = client.post(reverse("accounts:signup"), self.data(parent_name="", parent_phone=""))
        errors = response.context["form"].errors
        assert "parent_name" in errors and "parent_phone" in errors

    def test_pupil_must_give_birth_date(self, client):
        response = client.post(reverse("accounts:signup"), self.data(birth_date=""))
        assert "birth_date" in response.context["form"].errors

    def test_minor_signup_warns_about_authorization(self, client):
        response = client.post(reverse("accounts:signup"), self.data(), follow=True)
        assert "autorisation parentale" in response.content.decode()
        assert User.objects.get(username="lina").needs_parental_authorization


@pytest.mark.django_db
def test_validated_list_never_shows_none(login_as, front_desk, make_user):
    make_user("old", User.Role.PUPIL, birth_date=years_ago(15), parental_authorization_at=timezone.now())
    html = login_as(front_desk).get(reverse("accounts:authorizations")).content.decode()
    assert "None" not in html
