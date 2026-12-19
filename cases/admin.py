from django.contrib import admin
from .models import AnatomyModel, Case, CaseEvent

@admin.register(Case)
class CaseAdmin(admin.ModelAdmin):
    list_display = ["patient_name", "mrn", "age", "owner", "status","anatomy_model"]

@admin.register(CaseEvent)
class CaseEventAdmin(admin.ModelAdmin):
    list_display = ("case", "user", "field", "old_value", "new_value", "created_at")
    list_filter = ("field",)
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False

@admin.register(AnatomyModel)
class AnatomyModelAdmin(admin.ModelAdmin):
    list_display = ["name", "folder"]