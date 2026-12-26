from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.policies import AccessPolicy
from apps.core.mixins import NoStoreResponseMixin, RolePermissionMixin
from apps.indicators.reports import IndicatorReport
from apps.indicators.serializers import IndicatorFilterSerializer


class IndicatorController(NoStoreResponseMixin, RolePermissionMixin, APIView):
    """Entrega los indicadores de los tickets a los supervisores."""

    role_permissions = {"get": AccessPolicy.INDICATOR_READ}

    def get(self, request):
        filters = IndicatorFilterSerializer(data=request.query_params)
        filters.is_valid(raise_exception=True)
        return Response(IndicatorReport(**filters.validated_data).build())
