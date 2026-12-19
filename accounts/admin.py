from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User


@admin.register(User)
class ClinicianAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Clinician", {"fields": ("role",)}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("Clinician", {"fields": ("first_name", "last_name", "email", "role")}),)
    list_display = ("username", "email", "first_name", "last_name", "role", "is_staff")