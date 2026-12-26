from django.apps import AppConfig


class IndicatorsConfig(AppConfig):
    """Configuración del módulo de indicadores."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.indicators"
    label = "indicators"
    verbose_name = "Indicadores"
