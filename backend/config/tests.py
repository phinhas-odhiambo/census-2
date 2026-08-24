import json
from unittest.mock import MagicMock, patch

from django.test import RequestFactory, SimpleTestCase

from .views import health_check_view


class HealthCheckAPITest(SimpleTestCase):
    def test_health_check_endpoint_is_healthy(self):
        request = RequestFactory().get("/api/health/")

        cursor = MagicMock()
        cursor.fetchone.side_effect = [(1,), ("POSTGIS=\"3.5.2\"",)]

        with patch("config.views.connection.cursor") as mock_cursor:
            mock_cursor.return_value.__enter__.return_value = cursor
            response = health_check_view(request)

        self.assertEqual(response.status_code, 200)
        payload = json.loads(response.content.decode("utf-8"))
        self.assertEqual(payload["status"], "healthy")
        self.assertEqual(payload["database"], "healthy")
        self.assertEqual(payload["postgis"], "healthy")
