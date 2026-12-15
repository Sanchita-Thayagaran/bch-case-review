from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from cases.models import Case
DEMO_PASSWORD = "demo-pass-123" 

DEMO_USERS = [
    {
        "username": "Alice",
        "email": "alice@example.com",
        "first_name": "Alice",
        "last_name": "Reed",
        "role": "Radiologist",
        "cases": [
            ("Jordan Miles", "MRN-1001",12),
            ("Taylor Brooks", "MRN-1002", 8),
            ("Leonard Hayes", "MRN-1003", 15),
        ],
    },
    {
        "username": "Bob",
        "email": "bob@example.com",
        "first_name": "Bob",
        "last_name": "Grant",
        "role": "Orthopedic Surgeon",
        "cases": [
            ("Maya Foster", "MRN-2001", 10),
            ("Ethan Hayes", "MRN-2002", 7),
        ],
    },
]

class Command(BaseCommand):
    help ="Create demo users and made-up patient cases."

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()
        for data in DEMO_USERS:
            user, _ = User.objects.update_or_create(
                username=data["username"],
                defaults={
                    "email": data["email"],
                    "first_name": data["first_name"],
                    "last_name": data["last_name"],
                    "role": data["role"],
                },
            )
            user.set_password(DEMO_PASSWORD)
            user.save()
            for name, mrn, age in data["cases"]:
                Case.objects.update_or_create(
                    mrn=mrn,
                    defaults={
                        "owner": user,
                        "patient_name": name,
                        "age": age,
                    },
                )
                self.stdout.write(self.style.SUCCESS("Demo data ready"))