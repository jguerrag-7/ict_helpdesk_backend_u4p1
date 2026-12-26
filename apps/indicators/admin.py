from django.contrib import admin

from apps.indicators.models import SlaPolicy


@admin.register(SlaPolicy)
class SlaPolicyAdmin(admin.ModelAdmin):
    """Administración de las políticas de SLA."""

    list_display = ("priority", "hours", "updated_at")
    list_select_related = ("priority",)
