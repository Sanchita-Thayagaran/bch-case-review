from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase

from cases.models import Case


class SeedDemoTests(TestCase):
    def test_creates_two_users_and_five_cases(self):
        call_command("seed_demo")
        self.assertEqual(get_user_model().objects.count(), 2)
        self.assertEqual(Case.objects.count(), 5)

    def test_running_twice_makes_no_duplicates(self):
        call_command("seed_demo")
        call_command("seed_demo")
        self.assertEqual(Case.objects.count(), 5)

    def test_each_user_owns_their_cases(self):
        call_command("seed_demo")
        self.assertEqual(Case.objects.filter(owner__username="alice").count(), 3)
        self.assertEqual(Case.objects.filter(owner__username="bob").count(), 2)

    def test_password_is_hashed(self):
        call_command("seed_demo")
        alice = get_user_model().objects.get(username="alice")
        self.assertNotEqual(alice.password, "demo-pass-123")
        self.assertTrue(alice.check_password("demo-pass-123"))