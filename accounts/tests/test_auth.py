from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()

PASSWORD = "calma2026!"


def signup_payload(**overrides):
    payload = {
        "username": "nour",
        "first_name": "Nour",
        "last_name": "Kammoun",
        "email": "nour@calma.tn",
        "phone": "22 123 456",
        "role": User.Role.DEVELOPER,
        "password1": PASSWORD,
        "password2": PASSWORD,
    }
    payload.update(overrides)
    return payload


class SignUpTests(TestCase):
    """US1 – a visitor creates an account by choosing a profile."""

    def test_visitor_can_sign_up_with_a_client_profile(self):
        response = self.client.post(reverse("accounts:signup"), signup_payload())
        self.assertRedirects(response, reverse("home"))

        user = User.objects.get(username="nour")
        self.assertEqual(user.role, User.Role.DEVELOPER)
        self.assertEqual(user.email, "nour@calma.tn")
        self.assertTrue(user.check_password(PASSWORD))
        self.assertNotEqual(user.password, PASSWORD)

    def test_user_is_logged_in_right_after_signup(self):
        self.client.post(reverse("accounts:signup"), signup_payload())
        self.assertEqual(int(self.client.session["_auth_user_id"]), User.objects.get(username="nour").pk)

    def test_duplicate_email_is_refused(self):
        User.objects.create_user(username="amel", email="nour@calma.tn", password=PASSWORD)
        response = self.client.post(reverse("accounts:signup"), signup_payload())
        self.assertEqual(response.status_code, 200)
        self.assertIn("email", response.context["form"].errors)
        self.assertFalse(User.objects.filter(username="nour").exists())

    def test_a_visitor_cannot_choose_a_staff_role(self):
        response = self.client.post(reverse("accounts:signup"), signup_payload(role=User.Role.MANAGER))
        self.assertEqual(response.status_code, 200)
        self.assertIn("role", response.context["form"].errors)
        self.assertFalse(User.objects.filter(role=User.Role.MANAGER).exists())

    def test_password_must_be_confirmed(self):
        response = self.client.post(reverse("accounts:signup"), signup_payload(password2="autre-mot-de-passe"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("password2", response.context["form"].errors)


class LoginTests(TestCase):
    """US2 – log in / log out."""

    def setUp(self):
        self.user = User.objects.create_user(username="amel", email="amel@calma.tn", password=PASSWORD)

    def test_login_with_the_right_credentials(self):
        response = self.client.post(reverse("accounts:login"), {"username": "amel", "password": PASSWORD})
        self.assertRedirects(response, reverse("home"))

    def test_login_with_a_wrong_password_shows_an_error(self):
        response = self.client.post(reverse("accounts:login"), {"username": "amel", "password": "mauvais"})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors)

    def test_a_protected_page_sends_an_anonymous_visitor_to_the_login_page(self):
        response = self.client.get(reverse("accounts:profile"))
        self.assertRedirects(response, f"{reverse('accounts:login')}?next={reverse('accounts:profile')}")

    def test_logout_is_a_post_and_brings_the_user_back_home(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("accounts:logout"))
        self.assertRedirects(response, reverse("home"))
        self.assertNotIn("_auth_user_id", self.client.session)
