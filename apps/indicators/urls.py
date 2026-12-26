from django.urls import path

from apps.indicators.controllers import IndicatorController

app_name = "indicators"

urlpatterns = [path("indicators/", IndicatorController.as_view(), name="indicators")]
