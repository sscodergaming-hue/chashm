"""API-only server checks (web UI removed; desktop app is the client)."""
from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from server.app import create_app


class FrontendRemovedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="chashm-api-"))
        cls.app = create_app({
            "TESTING": True,
            "DB_PATH": str(cls.tmp / "api.db"),
            "UPLOAD_DIR": str(cls.tmp / "receipts"),
            "COOKIE_SECURE": False,
        })
        cls.client = cls.app.test_client()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_root_is_api_only(self):
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data.get("service"), "chashm")
        self.assertTrue(data.get("api"))

    def test_web_routes_removed(self):
        for path in ("/app", "/admin", "/manifest.webmanifest", "/sw.js", "/favicon.ico"):
            res = self.client.get(path)
            self.assertEqual(res.status_code, 404, path)

    def test_static_not_served(self):
        res = self.client.get("/static/js/app.js")
        self.assertEqual(res.status_code, 404)

    def test_health_still_works(self):
        res = self.client.get("/api/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.get_json().get("status"), "ok")
