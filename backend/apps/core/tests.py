from unittest.mock import patch

from django.test import override_settings
from rest_framework.test import APITestCase


class HealthEndpointTests(APITestCase):
    @override_settings(REDIS_URL="redis://localhost:6379/0")
    @patch("redis.Redis.ping", return_value=True)
    def test_health_returns_ok_when_dependencies_are_available(self, _ping):
        response = self.client.get("/api/v1/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")
        self.assertEqual(response.json()["database"], "ok")
        self.assertEqual(response.json()["redis"], "ok")
        self.assertIn("Content-Security-Policy", response.headers)

    @override_settings(REDIS_URL="redis://localhost:6379/0")
    @patch("redis.Redis.ping", side_effect=ConnectionError("offline"))
    def test_health_returns_503_when_redis_is_unavailable(self, _ping):
        response = self.client.get("/api/v1/health")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["status"], "unhealthy")
        self.assertEqual(response.json()["redis"], "unavailable")
