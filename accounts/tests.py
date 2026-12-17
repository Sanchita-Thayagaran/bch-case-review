from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


class AuthAndProfileTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="alice",
            password="demo-pass-123",
            first_name="Alice",
            email="alice@example.com",
        )

    def test_profile_needs_login(self):
        response = self.client.get(reverse("profile"))
        self.assertRedirects(response, "/accounts/login/?next=/accounts/profile/")

    def test_login_with_right_password(self):
        response = self.client.post(
            reverse("login"), {"username": "alice", "password": "demo-pass-123"}
        )
        self.assertRedirects(response, reverse("case_list"))

    def test_login_with_wrong_password_fails(self):
        response = self.client.post(
            reverse("login"), {"username": "alice", "password": "wrong"}
        )
        self.assertContains(response, "Wrong username/email or password")

    def test_user_can_change_name(self):
        self.client.force_login(self.user)
        self.client.post(reverse("profile"), {"first_name": "Al", "last_name": "Reed"})
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, "Al")
        self.assertEqual(self.user.last_name, "Reed")

    def test_logout_needs_post_and_ends_session(self):
        self.client.force_login(self.user)
        self.client.post(reverse("logout"))
        response = self.client.get(reverse("profile"))
        self.assertEqual(response.status_code, 302)

    def test_profile_shows_name_email_and_role(self):
        self.user.role = "Radiologist"
        self.user.save()
        self.client.force_login(self.user)
        response = self.client.get(reverse("profile"))
        self.assertContains(response, "alice@example.com")
        self.assertContains(response, "Radiologist")
        self.assertContains(response, "Alice")

class ProfileSecurityTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="carol", password="pass-12345", role="Radiologist"
        )
        self.client.force_login(self.user)

    def test_profile_post_cannot_change_admin_fields(self):
        self.client.post(reverse("profile"), {
            "first_name": "Carol",
            "last_name": "Test",
            "is_staff": "on",
            "is_superuser": "on",
            "role": "Admin",
        })
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, "Carol")
        self.assertFalse(self.user.is_staff)
        self.assertFalse(self.user.is_superuser)
        self.assertEqual(self.user.role, "Radiologist")

    def test_admin_is_closed_to_non_staff(self):
        response = self.client.get("/admin/")
        self.assertEqual(response.status_code, 302)

class EmailLoginTests(TestCase):
    def setUp(self):
        get_user_model().objects.create_user(
            username="nora", password="pass-12345", email="nora@example.com"
        )

    def login(self, name, password="pass-12345"):
        return self.client.post(reverse("login"), {"username": name, "password": password})

    def test_login_with_email(self):
        self.assertRedirects(self.login("nora@example.com"), reverse("case_list"))

    def test_email_is_case_insensitive(self):
        self.assertRedirects(self.login("NORA@example.com"), reverse("case_list"))

    def test_email_with_wrong_password_fails(self):
        self.assertContains(self.login("nora@example.com", "wrong"), "Wrong username/email or password")

    def test_shared_email_cannot_log_in(self):
        get_user_model().objects.create_user(
            username="nora2", password="pass-12345", email="nora@example.com"
        )
        self.assertContains(self.login("nora@example.com"), "Wrong username/email or password")

    def test_login_page_says_username_or_email(self):
        self.assertContains(self.client.get(reverse("login")), "Username or email")