"""Small standard-library test suite for ProjectKart.

Run from the project root:
    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import os
import shutil
import sqlite3
import unittest
import uuid
from pathlib import Path

import app as projectkart

TEST_ADMIN_EMAIL = "test-admin@example.com"
TEST_ADMIN_PASSWORD = "TestPass123"


class ProjectKartTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_dir = (
            Path(__file__).resolve().parent.parent
            / f".projectkart-tests-{uuid.uuid4().hex}"
        )
        cls.temp_dir.mkdir()
        projectkart.app.config.update(
            TESTING=True,
            DATABASE=str(cls.temp_dir / "test.sqlite3"),
        )
        os.environ["ADMIN_EMAIL"] = TEST_ADMIN_EMAIL
        os.environ["ADMIN_PASSWORD"] = TEST_ADMIN_PASSWORD
        projectkart.init_database(reset=True)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.temp_dir, ignore_errors=True)

    def setUp(self):
        self.client = projectkart.app.test_client()

    def test_postgres_connection_translates_sqlite_placeholders(self):
        class FakeConnection:
            sql = ""
            params = ()

            def execute(self, sql, params):
                self.sql = sql
                self.params = params

        connection = FakeConnection()
        projectkart.PostgresConnection(connection).execute(
            "SELECT * FROM projects WHERE id = ? AND active = ?", (7, 1)
        )
        self.assertEqual(
            connection.sql,
            "SELECT * FROM projects WHERE id = %s AND active = %s",
        )
        self.assertEqual(connection.params, (7, 1))

    def test_postgres_row_supports_mapping_and_sqlite_style_indexing(self):
        row = projectkart.PostgresRow((("id", 7), ("slug", "demo")))
        self.assertEqual(row["slug"], "demo")
        self.assertEqual(row[0], 7)
        self.assertEqual(dict(row), {"id": 7, "slug": "demo"})

    def test_storefront_and_every_project_page_load(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"ProjectKart", response.data)

        payload = self.client.get("/api/projects").get_json()
        self.assertGreaterEqual(payload["count"], 10)
        for project in payload["projects"]:
            page = self.client.get(f"/project/{project['slug']}")
            self.assertEqual(page.status_code, 200, project["slug"])

    def test_existing_database_gets_optional_demo_url_column(self):
        legacy_path = self.temp_dir / "legacy.sqlite3"
        legacy_schema = projectkart.SCHEMA_PATH.read_text(encoding="utf-8").replace(
            "    demo_url TEXT NOT NULL DEFAULT '',\n", ""
        )
        db = sqlite3.connect(legacy_path)
        db.row_factory = sqlite3.Row
        db.executescript(legacy_schema)
        projectkart.seed_database(db)
        original_count = db.execute("SELECT COUNT(*) FROM projects").fetchone()[0]
        db.commit()
        db.close()

        original_database = projectkart.app.config["DATABASE"]
        try:
            projectkart.app.config["DATABASE"] = str(legacy_path)
            projectkart.init_database()
        finally:
            projectkart.app.config["DATABASE"] = original_database

        migrated = sqlite3.connect(legacy_path)
        try:
            project_count = migrated.execute("SELECT COUNT(*) FROM projects").fetchone()[0]
            demo_url = migrated.execute("SELECT demo_url FROM projects LIMIT 1").fetchone()[0]
        finally:
            migrated.close()
        self.assertEqual(project_count, original_count)
        self.assertEqual(demo_url, "")

    def test_order_totals_are_calculated_server_side(self):
        projects = self.client.get("/api/projects").get_json()["projects"]
        selected = projects[:2]
        response = self.client.post(
            "/api/orders",
            json={
                "name": "Test Client",
                "email": "client@example.com",
                "phone": "0727303107",
                "items": [item["id"] for item in selected],
                "consent": True,
                "subtotal": 1,
                "price": 1,
            },
        )
        self.assertEqual(response.status_code, 201)
        order = response.get_json()["order"]
        expected = sum(item["price"] for item in selected)
        self.assertEqual(order["subtotal"], expected)
        self.assertNotEqual(order["subtotal"], 1)
        self.assertIn("wa.me/254727303107", order["whatsapp_url"])

        page = self.client.get(f"/success/{order['ref']}")
        self.assertEqual(page.status_code, 200)

    def test_order_validation(self):
        response = self.client.post(
            "/api/orders",
            json={
                "name": "A",
                "email": "not-an-email",
                "phone": "123",
                "items": [],
                "consent": False,
            },
        )
        self.assertEqual(response.status_code, 400)

    def test_custom_brief(self):
        response = self.client.post(
            "/api/requests",
            json={
                "name": "Brief Client",
                "email": "brief@example.com",
                "phone": "0727303107",
                "project_type": "School system",
                "budget": "KSh 100,000 – 200,000",
                "timeline": "Within 2 months",
                "details": "I need a school management system for a growing academy in Kitale.",
                "consent": True,
            },
        )
        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.get_json()["ref"].startswith("REQ-"))

    def test_admin_login_and_project_crud(self):
        self.assertEqual(self.client.get("/api/admin/stats").status_code, 401)

        login = self.client.post(
            "/api/admin/login",
            json={"email": TEST_ADMIN_EMAIL, "password": TEST_ADMIN_PASSWORD},
        )
        self.assertEqual(login.status_code, 200)
        token = login.get_json()["csrf_token"]
        headers = {"X-CSRF-Token": token}

        payload = {
            "title": "Test Landing Page",
            "slug": "test-landing-page",
            "category_slug": "landing-pages",
            "tagline": "A short test tagline for the landing page.",
            "description": "This description is long enough to pass validation for the automated test suite.",
            "price": 19000,
            "delivery_days": 3,
            "revisions": 1,
            "support_days": 14,
            "badge": "Test",
            "image": "/static/img/project-placeholder.svg",
            "demo_url": "https://school.example.com",
            "tech": ["HTML5", "CSS3"],
            "features": ["One page", "Contact form"],
            "featured": False,
            "active": True,
        }
        created = self.client.post("/api/admin/projects", json=payload, headers=headers)
        self.assertEqual(created.status_code, 201)
        project_id = created.get_json()["project"]["id"]
        self.assertEqual(created.get_json()["project"]["demo_url"], payload["demo_url"])

        payload["price"] = 21000
        updated = self.client.put(
            f"/api/admin/projects/{project_id}", json=payload, headers=headers
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.get_json()["project"]["price"], 21000)
        project_page = self.client.get("/project/test-landing-page")
        self.assertIn(b'href="https://school.example.com"', project_page.data)
        self.assertIn(b"View live project", project_page.data)
        storefront = self.client.get("/")
        self.assertIn(b'href="https://school.example.com"', storefront.data)
        public_project = self.client.get(f"/api/projects?ids={project_id}").get_json()["projects"][0]
        self.assertEqual(public_project["demo_url"], payload["demo_url"])

        payload["demo_url"] = "javascript:alert(1)"
        invalid_update = self.client.put(
            f"/api/admin/projects/{project_id}", json=payload, headers=headers
        )
        self.assertEqual(invalid_update.status_code, 400)

        deleted = self.client.delete(
            f"/api/admin/projects/{project_id}", headers=headers
        )
        self.assertEqual(deleted.status_code, 200)

    def test_admin_write_requires_csrf(self):
        self.client.post(
            "/api/admin/login",
            json={"email": TEST_ADMIN_EMAIL, "password": TEST_ADMIN_PASSWORD},
        )
        response = self.client.post(
            "/api/admin/projects", json={"title": "No CSRF token"}
        )
        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
