import os
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import unittest
import mongomock
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.api.app import create_app

KEY = "web-dashboard-test-key-at-least-32-characters"
USERS = {KEY: {"id": "viewer", "name": "Người theo dõi", "devices": ["esp32-01"]}}


class WebDashboardTests(unittest.TestCase):
    def app(self):
        return create_app(
            SimpleNamespace(db=mongomock.MongoClient(tz_aware=True).db), USERS
        )

    def test_web_assets_are_served_by_api_without_exposing_config(self):
        with patch.dict(os.environ, {"MOBILE_WEB_ORIGINS": ""}):
            client = TestClient(self.app())
            response = client.get("/web/")
            self.assertEqual(response.status_code, 200)
            self.assertIn("Signal Lab", response.text)
            self.assertEqual(response.headers["cache-control"], "no-store")
            for asset in (
                "styles.css",
                "app.mjs",
                "client.mjs",
                "BeVietnamPro-Regular.ttf",
            ):
                self.assertEqual(client.get("/web/" + asset).status_code, 200)
            self.assertEqual(client.get("/web/.env").status_code, 404)
            self.assertNotIn(KEY, response.text)
            self.assertEqual(client.get("/v1/profile").status_code, 401)
            self.assertEqual(client.get("/").url.path, "/web/")

    def test_same_origin_web_uses_existing_authenticated_overview(self):
        client = TestClient(self.app())
        response = client.get(
            "/v1/devices/esp32-01/overview", headers={"Authorization": "Bearer " + KEY}
        )
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.json()["latest"])
        self.assertIsNone(response.json()["steps"]["total"])

    def test_optional_cors_is_explicit_and_preflight_does_not_require_a_key(self):
        with patch.dict(os.environ, {"MOBILE_WEB_ORIGINS": "https://care.example.org"}):
            client = TestClient(self.app())
            headers = {
                "Origin": "https://care.example.org",
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "authorization,content-type",
            }
            r = client.options("/v1/profile", headers=headers)
            self.assertEqual(r.status_code, 200)
            self.assertEqual(
                r.headers["access-control-allow-origin"], "https://care.example.org"
            )
            r = client.options(
                "/v1/profile",
                headers={**headers, "Origin": "https://other.example.org"},
            )
            self.assertEqual(r.status_code, 400)
            self.assertNotIn("access-control-allow-origin", r.headers)

    def test_wildcard_and_credential_origins_are_rejected(self):
        for origin in (
            "*",
            "https://user:secret@example.org",
            "https://example.org/path",
        ):
            with patch.dict(os.environ, {"MOBILE_WEB_ORIGINS": origin}):
                with self.assertRaises(RuntimeError):
                    self.app()
