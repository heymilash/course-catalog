"""Focused transport/authorization tests; do not modify a database."""
import os
import unittest
import logging
from unittest.mock import patch

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://unused:unused@localhost/unused")
os.environ.setdefault("SECRET_KEY", "test-only-signing-key-at-least-32-characters")

from fastapi.testclient import TestClient

import auth
from db import get_db
from main import app

class FoundationTests(unittest.TestCase):
    def setUp(self):
        app.dependency_overrides[get_db] = lambda: None
        self.client = TestClient(app)
        auth.login_limiter.clear_all()

    def tearDown(self):
        app.dependency_overrides.pop(get_db, None)

    def test_guest_protected_rest_routes(self):
        for method, url, body in [
            ("POST", "/courses/example/like", None),
            ("POST", "/students", {"name": "Student", "email": "student@example.test"}),
            ("GET", "/students/1", None),
            ("GET", "/students/1/enrollments", None),
            ("POST", "/enrollments", {"courseId": "example", "studentId": 1}),
        ]:
            with self.subTest(url=url):
                response = self.client.request(method, url, json=body)
                self.assertEqual(response.status_code, 401)
                self.assertEqual(response.headers["content-type"], "application/problem+json")

    def test_hosted_postgres_urls_use_installed_driver(self):
        from config import Settings

        for url in ("postgres://user:password@host/db", "postgresql://user:password@host/db", "postgresql+psycopg://user:password@host/db"):
            settings = Settings(_env_file=None, database_url=url, secret_key="x" * 32)
            self.assertEqual(settings.database_url, "postgresql+psycopg://user:password@host/db")

    def test_invalid_catalog_parameters(self):
        for query in ("level=x", "sort=x", "page_size=101"):
            with self.subTest(query=query):
                response = self.client.get("/courses?" + query)
                self.assertEqual(response.status_code, 422)
                self.assertIn("message", response.json()["errors"][0])

    def test_refusals_are_audited_without_request_secrets(self):
        with self.assertLogs("problem", level="WARNING") as captured:
            response = self.client.get("/students/1")
        self.assertEqual(response.status_code, 401)
        self.assertIn("status=401", captured.output[0])
        self.assertIn("user_id=anonymous", captured.output[0])
        self.assertNotIn("Authorization", captured.output[0])

    def test_websocket_log_redacts_ticket(self):
        from log_safety import RedactTickets

        record = logging.LogRecord("uvicorn.error", logging.INFO, "", 0,
                                   '"WebSocket %s" [accepted]',
                                   ("/ws?ticket=sample-secret&other=value",), None)
        self.assertTrue(RedactTickets().filter(record))
        self.assertNotIn("sample-secret", record.getMessage())
        self.assertIn("ticket=[redacted]", record.getMessage())

    def test_password_boundaries(self):
        for password in ("x" * 7, "x" * 129):
            response = self.client.post("/auth/register", json={
                "email": "student@example.test", "name": "Student", "password": password,
            })
            self.assertEqual(response.status_code, 422)
        with patch("auth.services.register") as register:
            register.return_value = {"id": 1, "email": "student@example.test", "role": "student", "student_id": 1}
            response = self.client.post("/auth/register", json={
                "email": "STUDENT@example.test", "name": "Student", "password": "x" * 8,
            })
            self.assertEqual(response.status_code, 201)
            self.assertEqual(register.call_args.args[2], "student@example.test")

    def test_sixth_failed_login_is_limited(self):
        with patch("auth.authenticate", return_value=None):
            for _ in range(5):
                self.assertEqual(self.client.post("/auth/login", data={
                    "username": "test@example.test", "password": "incorrect",
                }).status_code, 401)
            response = self.client.post("/auth/login", data={
                "username": "test@example.test", "password": "incorrect",
            })
            self.assertEqual(response.status_code, 429)
            self.assertIn("retry-after", response.headers)

    def test_graphql_guest_cannot_access_private_data_or_mutate(self):
        for query in (
            '{ student(id:"1") { name } }',
            '{ enrollments { id } }',
            'mutation { likeCourse(id:"course") { course { id } } }',
            'mutation { enroll(input:{courseId:"course", studentId:"1"}) { enrollment { id } } }',
        ):
            with self.subTest(query=query):
                result = self.client.post("/graphql", json={"query": query}).json()
                self.assertTrue(result.get("errors"))


if __name__ == "__main__":
    unittest.main()
