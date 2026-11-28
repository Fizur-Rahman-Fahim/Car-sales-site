import logging

import redis
from django.db import connection
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

logger = logging.getLogger(__name__)


@extend_schema(
    responses={
        200: OpenApiResponse(description="Infrastructure dependencies are healthy"),
        503: OpenApiResponse(description="One or more dependencies are unavailable"),
    },
)
@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    database_ok = False
    redis_ok = False

    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        database_ok = True
    except Exception:
        logger.exception("Health check database probe failed")

    try:
        from django.conf import settings

        redis.Redis.from_url(settings.REDIS_URL, socket_timeout=1).ping()
        redis_ok = True
    except Exception:
        logger.exception("Health check Redis probe failed")

    payload = {
        "status": "ok" if database_ok and redis_ok else "unhealthy",
        "database": "ok" if database_ok else "unavailable",
        "redis": "ok" if redis_ok else "unavailable",
    }
    return Response(payload, status=200 if database_ok and redis_ok else 503)
