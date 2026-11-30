from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsStaffOrAdmin

from . import services
from .serializers import DashboardStatsSerializer


class DashboardStatsView(APIView):
    permission_classes = (IsAuthenticated, IsStaffOrAdmin)

    @extend_schema(
        tags=["Admin"],
        summary="Get staff dashboard statistics",
        responses=DashboardStatsSerializer,
    )
    def get(self, request):
        return Response(DashboardStatsSerializer(services.get_dashboard_stats()).data)
