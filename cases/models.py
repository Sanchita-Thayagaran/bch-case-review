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

class CaseEvent(models.Model):
    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name="events")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="case_events"
    )
    field = models.CharField(max_length=50)
    old_value = models.TextField(blank=True)
    new_value = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.case.mrn} {self.field} by {self.user}"

class Marker(models.Model):
    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name="markers")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="markers"
    )
    part = models.CharField(max_length=50, blank=True)
    x = models.FloatField()
    y = models.FloatField()
    z = models.FloatField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self):
        return f"{self.case.mrn} marker on {self.part or 'model'}"
    