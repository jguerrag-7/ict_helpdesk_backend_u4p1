from django.core.validators import MinValueValidator
from django.db import models

from apps.core.models import TimeStampedModelMixin


class SlaPolicy(TimeStampedModelMixin):
    """Plazo máximo, en horas de calendario, para resolver los tickets de una prioridad."""

    priority = models.OneToOneField(
        "priorities.Priority", verbose_name="prioridad", on_delete=models.CASCADE, related_name="sla_policy"
    )
    hours = models.PositiveSmallIntegerField("horas", validators=[MinValueValidator(1)])

    class Meta:
        verbose_name = "política de SLA"
        verbose_name_plural = "políticas de SLA"
        ordering = ["hours"]

    def __str__(self):
        return f"{self.priority}: {self.hours} h"
