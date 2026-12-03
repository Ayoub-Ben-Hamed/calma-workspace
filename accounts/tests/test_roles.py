"""US3 – rôles du personnel et contrôle d'accès."""
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()

PASSWORD = "calma2026!"


class RoleHelpersTests(TestCase):
    def test_client_roles_and_staff_roles_are_disjoint(self):
        self.assertFalse(set(User.CLIENT_ROLES) & set(User.STAFF_ROLES))

    def test_a_student_is_a_client(self):
        user = User.objects.create_user("amel", password=PASSWORD, role=User.Role.STUDENT)
        self.assertTrue(user.is_client)
        self.assertFalse(user.is_manager)

    def test_a_manager_is_a_manager_and_not_a_client(self):
        user = User.objects.create_user("gerant", password=PASSWORD, role=User.Role.MANAGER)
        self.assertTrue(user.is_manager)
        self.assertFalse(user.is_client)

    def test_a_superuser_is_treated_as_a_manager(self):
        user = User.objects.create_superuser("root", password=PASSWORD)
        self.assertTrue(user.is_manager)


class StaffAccountTests(TestCase):
    def setUp(self):
        self.manager = User.objects.create_user("gerant", password=PASSWORD, role=User.Role.MANAGER)
        self.client_user = User.objects.create_user("amel", password=PASSWORD, role=User.Role.STUDENT)

    def test_the_manager_sees_the_staff_list(self):
        self.client.force_login(self.manager)
        response = self.client.get(reverse("accounts:staff_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Personnel")

    def test_the_manager_creates_a_staff_account(self):
        self.client.force_login(self.manager)
        response = self.client.post(reverse("accounts:staff_create"), {
            "username": "accueil",
            "first_name": "Karim",
            "last_name": "Ben Salah",
            "email": "accueil@calma.tn",
            "phone": "22 000 111",
            "role": User.Role.FRONT_DESK,
            "password1": PASSWORD,
            "password2": PASSWORD,
        })
        self.assertRedirects(response, reverse("accounts:staff_list"))
        created = User.objects.get(username="accueil")
        self.assertEqual(created.role, User.Role.FRONT_DESK)
        self.assertTrue(created.is_front_desk)

    def test_a_client_gets_a_403_on_the_staff_pages(self):
        self.client.force_login(self.client_user)
        for url in (reverse("accounts:staff_list"), reverse("accounts:staff_create")):
            self.assertEqual(self.client.get(url).status_code, 403)

    def test_an_anonymous_visitor_is_sent_to_the_login_page(self):
        response = self.client.get(reverse("accounts:staff_list"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response["Location"])
