from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.conf import settings
from django.core.management.base import CommandError
from cases.models import AnatomyModel, Case

DEMO_PASSWORD = "demo-pass-123" 

DEMO_USERS = [
    {
        "username": "alice",
        "email": "alice@example.com",
        "first_name": "Alice",
        "last_name": "Reed",
        "role": "Radiologist",
        "cases": [
            ("Jordan Miles", "MRN-1001", 12),
            ("Priya Shah", "MRN-1002", 8),
            ("Leo Turner", "MRN-1003", 15),
        ],
    },
    {
        "username": "bob",
        "email": "bob@example.com",
        "first_name": "Bob",
        "last_name": "Grant",
        "role": "Orthopedic Surgeon",
        "cases": [
            ("Maya Chen", "MRN-2001", 10),
            ("Sam Ortiz", "MRN-2002", 6),
        ],
    },
]


class Command(BaseCommand):
    help = "Create demo users and made-up patient cases."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("seed_demo is for development only")
        User = get_user_model()
        knee, _ = AnatomyModel.objects.get_or_create(
            folder="knee", defaults={"name": "Knee (BodyParts3D, generic)"}
        )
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
                    defaults={"owner": user, "patient_name": name, "age": age, "anatomy_model": knee},
                )
        self.stdout.write(self.style.SUCCESS("Demo data ready."))