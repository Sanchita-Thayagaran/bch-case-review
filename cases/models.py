from django.conf import settings
from django.db import models


# Create your models here.
class Case(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "New"
        IN_REVIEW = "in_review", "In Review"
        DONE = "done", "Done"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="cases",
    )
    patient_name = models.CharField(max_length=100)
    mrn = models.CharField("Patient ID", max_length=20, unique=True)
    age = models.PositiveBigIntegerField()
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.NEW
    )
    note = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta: 
        ordering = ["patient_name"]

    def __str__(self):
        return f"{self.patient_name} ({self.mrn})"