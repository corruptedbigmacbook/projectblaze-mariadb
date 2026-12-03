from unittest.mock import patch
from django.test import SimpleTestCase
import os
import pymysql
from unittest import skipUnless

class LiveMetricsAPITests(SimpleTestCase):

    @patch("dashboard.views.get_live_metrics")
    def test_api_returns_metrics(self, mock_metrics):

        mock_metrics.return_value = [
            {
                "pole_code": "BLZ-001",
                "reading_count": 100,
                "avg_battery": 75.0,
                "avg_lamp_power_w": 55.0,
            }
        ]

        response = self.client.get("/api/live-metrics/")

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json()["metrics"],
            mock_metrics.return_value
        )

@skipUnless(
    os.getenv("RUN_MARIADB_TESTS") == "1",
    "Requires MariaDB with DuckDB"
)
class MariaDBIntegrationTests(SimpleTestCase):

    def test_cross_engine_query(self):
        from dashboard.views import get_live_metrics

        metrics = get_live_metrics()

        self.assertGreater(len(metrics), 0)

        for metric in metrics:
            self.assertIn("pole_code", metric)
            self.assertIn("reading_count", metric)
            self.assertIn("avg_battery", metric)
            self.assertGreater(metric["reading_count"], 0)