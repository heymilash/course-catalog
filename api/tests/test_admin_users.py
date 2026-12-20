"""Account administration authorization and data lifecycle on a disposable database."""
import os
import secrets
import unittest

TEST_URL = os.environ.get("CATALOG_TEST_DATABASE_URL")
if TEST_URL:
    os.environ["DATABASE_URL"] = TEST_URL
    os.environ.setdefault("SECRET_KEY", secrets.token_urlsafe(48))


@unittest.skipUnless(TEST_URL, "Requires a disposable migrated database")
class AdminUsersIntegration(unittest.TestCase):
    def test_permissions_edit_and_delete(self):
        from fastapi.testclient import TestClient
        from sqlalchemy import delete, select
        from db import SessionLocal
        from main import app
        from models import Student, User
        from security import password_hash

        marker = secrets.token_hex(8)
        admin_email = f"account-admin-{marker}@example.test"
        email = f"account-student-{marker}@example.test"
        new_email = f"account-updated-{marker}@example.test"
        password = secrets.token_urlsafe(24)
        with SessionLocal() as db:
            admin_user = User(email=admin_email, password_hash=password_hash.hash(password), role="admin")
            db.add(admin_user)
            db.commit()
            admin_id = admin_user.id
        try:
            with TestClient(app) as client:
                def login(address):
                    res = client.post("/auth/login", data={"username": address, "password": password})
                    self.assertEqual(res.status_code, 200)
                    return {"Authorization": "Bearer " + res.json()["access_token"]}
                admin = login(admin_email)
                registered = client.post("/auth/register", json={"name": f"Test Student {marker}", "email": email, "password": password})
                self.assertEqual(registered.status_code, 201)
                user_id = registered.json()["id"]
                student_id = registered.json()["studentId"]
                student = login(email)
                matched = client.get("/admin/users", headers=admin, params={"q": email})
                self.assertEqual(matched.status_code, 200)
                self.assertEqual([item["id"] for item in matched.json()["users"]], [user_id])
                by_name = client.get("/admin/users", headers=admin, params={"q": f"test student {marker}"})
                self.assertIn(user_id, [item["id"] for item in by_name.json()["users"]])
                literal = client.get("/admin/users", headers=admin, params={"q": "%_"}).json()
                self.assertNotIn(user_id, [item["id"] for item in literal["users"]])
                self.assertEqual(client.get("/admin/users").status_code, 401)
                self.assertEqual(client.get("/admin/users", headers=student).status_code, 403)
                self.assertEqual(client.put(f"/admin/users/{user_id}", headers=student, json={"name":"Changed", "email":new_email}).status_code, 403)
                self.assertEqual(client.delete(f"/admin/users/{user_id}", headers=student).status_code, 403)
                self.assertEqual(client.delete(f"/admin/users/{admin_id}", headers=admin).status_code, 403)
                self.assertEqual(client.put(f"/admin/users/{admin_id}", headers=admin, json={"name":"Admin", "email":new_email}).status_code, 403)
                self.assertEqual(client.put(f"/admin/users/{user_id}", headers=admin, json={"name":"Changed Name", "email":new_email}).status_code, 200)
                with SessionLocal() as db:
                    self.assertEqual(db.get(Student, student_id).email, new_email)
                    self.assertEqual(db.get(Student, student_id).name, "Changed Name")
                self.assertEqual(client.delete(f"/admin/users/{user_id}", headers=admin).status_code, 204)
                self.assertEqual(client.get("/me", headers=student).status_code, 401)
                with SessionLocal() as db:
                    self.assertIsNone(db.get(Student, student_id))
        finally:
            with SessionLocal() as db:
                for entry in db.scalars(select(Student).where(Student.email.in_([email, new_email]))).all():
                    db.execute(delete(User).where(User.student_id == entry.id))
                    db.delete(entry)
                db.execute(delete(User).where(User.email == admin_email))
                db.commit()
