"""Automated backend & AI integration tests for FloodGuard AI."""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config
import database as db
import app as fg_app


class FloodGuardTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp_fd, self.tmp_db_path = tempfile.mkstemp(suffix=".db")
        os.close(self.tmp_fd)
        config.DB_PATH = self.tmp_db_path
        db.DB_PATH = self.tmp_db_path
        db.init_db()
        fg_app.app.config["TESTING"] = True
        self.client = fg_app.app.test_client()

    def tearDown(self):
        if os.path.exists(self.tmp_db_path):
            os.remove(self.tmp_db_path)

    def test_html_routes_load(self):
        for route in ["/", "/dashboard", "/weather", "/map", "/report", "/intelligence", "/calendar", "/admin"]:
            res = self.client.get(route)
            self.assertEqual(res.status_code, 200, f"Route {route} failed")
            self.assertIn(b"FloodGuard AI", res.data)

    def test_overview_scenarios_and_ai_sections(self):
        for scenario in ["live", "heavy_rain", "extreme_heat", "cold_wave"]:
            res = self.client.get(f"/api/overview?location_id=guwahati&scenario={scenario}")
            self.assertEqual(res.status_code, 200)
            data = res.get_json()
            self.assertEqual(len(data["locations"]), len(config.MONITORED_LOCATIONS))
            self.assertIn("risk", data["selected"])
            self.assertIn("weather_to_needs", data["selected"])
            self.assertIn("recommendations", data["selected"])
            self.assertIn("smart_needs", data["selected"])
            self.assertEqual(len(data["selected"]["three_day_calendar"]), 3)
            self.assertIn("rising_risk_locations", data["future_impact"])

    def test_request_lifecycle_and_filters(self):
        # Seed data present
        initial = self.client.get("/api/requests").get_json()
        self.assertGreaterEqual(len(initial["requests"]), 8)

        # Create citizen request
        res_post = self.client.post(
            "/api/requests",
            json={
                "requester_name": "Test Citizen",
                "location_id": "kochi",
                "people_affected": 75,
                "need_category": "Drinking water",
                "quantity_required": "400 litres",
                "additional_info": "Ward 4 road flooded",
            },
        )
        self.assertEqual(res_post.status_code, 201)
        req_id = res_post.get_json()["request"]["id"]

        # Update status
        res_patch = self.client.patch(
            f"/api/requests/{req_id}",
            json={"status": "Approved", "coordinator_notes": "Dispatching tanker"},
        )
        self.assertEqual(res_patch.status_code, 200)
        self.assertEqual(res_patch.get_json()["request"]["status"], "Approved")
        self.assertEqual(res_patch.get_json()["request"]["coordinator_notes"], "Dispatching tanker")

        # Filter by status and location
        res_filt = self.client.get("/api/requests?status=Approved&location_id=kochi").get_json()
        self.assertTrue(any(item["id"] == req_id for item in res_filt["requests"]))

    def test_request_validation_rejects_invalid_input(self):
        res = self.client.post(
            "/api/requests",
            json={
                "location_id": "kochi",
                "people_affected": 0,
                "need_category": "Food",
                "quantity_required": "10",
            },
        )
        self.assertEqual(res.status_code, 400)

    def test_coordinator_smart_needs_adjustment_and_reset(self):
        res_adj = self.client.post(
            "/api/smart-needs/guwahati/adjust",
            json={
                "adjusted_affected_people": 500,
                "buffer_days": 3,
                "water_per_person_day": 4.0,
                "food_per_person_day": 2.0,
                "blanket_ratio": 0.3,
                "notes": "Coordinator field override",
            },
        )
        self.assertEqual(res_adj.status_code, 200)

        ov = self.client.get("/api/overview?location_id=guwahati&scenario=heavy_rain").get_json()
        smart = ov["selected"]["smart_needs"]
        self.assertEqual(smart["estimated_people_affected"], 500)
        self.assertTrue(smart["assumptions"]["is_coordinator_adjusted"])

        res_del = self.client.delete("/api/smart-needs/guwahati/adjust")
        self.assertEqual(res_del.status_code, 200)

        ov2 = self.client.get("/api/overview?location_id=guwahati&scenario=heavy_rain").get_json()
        self.assertFalse(ov2["selected"]["smart_needs"]["assumptions"]["is_coordinator_adjusted"])

    def test_custom_city_weather_endpoint(self):
        res = self.client.get("/api/weather/custom?lat=51.5&lon=-0.12&name=London&scenario=live")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(len(data["three_day_calendar"]), 3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
