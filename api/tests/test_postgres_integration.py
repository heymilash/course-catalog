"""Run only against an explicitly supplied disposable migrated PostgreSQL DB."""
import os
import secrets
import tempfile
import unittest

TEST_URL = os.environ.get("CATALOG_TEST_DATABASE_URL")
if TEST_URL:
    os.environ["DATABASE_URL"] = TEST_URL
    os.environ.setdefault("SECRET_KEY", secrets.token_urlsafe(48))


@unittest.skipUnless(TEST_URL, "Set CATALOG_TEST_DATABASE_URL to a disposable migrated database")
class PostgresIntegration(unittest.TestCase):
    def test_live_ai_validation_and_embedding_failure_do_not_corrupt_courses(self):
        """Exercise the live-mode boundary without a key, network, or paid calls."""
        from unittest.mock import patch

        from fastapi.testclient import TestClient
        from sqlalchemy import delete, select

        from config import settings
        from db import SessionLocal
        from main import app
        from models import Course, Enrollment, Student, User
        from security import password_hash
        from services import ServiceError

        marker = secrets.token_hex(8)
        admin_email = f"ai-admin-{marker}@example.test"
        student_email = f"ai-student-{marker}@example.test"
        password = secrets.token_urlsafe(24)
        course_id, enrolled_id = f"ai-eligible-{marker}", f"ai-enrolled-{marker}"
        old_mode, old_key = settings.ai_mode, settings.openai_api_key
        with SessionLocal() as db:
            db.add(User(email=admin_email, password_hash=password_hash.hash(password), role="admin"))
            db.commit()

        try:
            with TestClient(app) as client:
                def bearer(email):
                    response = client.post("/auth/login", data={"username": email, "password": password})
                    self.assertEqual(response.status_code, 200)
                    return {"Authorization": "Bearer " + response.json()["access_token"]}

                admin = bearer(admin_email)
                registration = client.post("/auth/register", json={"name": "AI Test", "email": student_email, "password": password})
                self.assertEqual(registration.status_code, 201)
                student_id = registration.json()["studentId"]
                student = bearer(student_email)
                for identifier in (course_id, enrolled_id):
                    response = client.post("/courses", headers=admin, json={"id": identifier, "title": "AI Test Course", "description": "Initial description", "credits": 1, "level": "beginner"})
                    self.assertEqual(response.status_code, 201)
                self.assertEqual(client.post("/enrollments", headers=student, json={"courseId": enrolled_id, "studentId": student_id}).status_code, 201)

                settings.ai_mode = "live"
                settings.openai_api_key = ""
                unavailable = client.get("/search", headers=student, params={"q": "course"})
                self.assertEqual(unavailable.status_code, 503)
                self.assertTrue(unavailable.json()["type"].endswith("/ai-unavailable"))

                bad = '{"recommendations":[{"courseId":"unknown-course","reason":"x"}]}'
                good = '{"recommendations":[{"courseId":"' + course_id + '","reason":"Relevant"}]}'
                with patch("ai_service.chat", side_effect=[bad, good]) as chat:
                    result = client.post("/ai/recommend", headers=student, json={"interests": "web development"})
                self.assertEqual(result.status_code, 200, result.text)
                self.assertEqual(chat.call_count, 2)
                self.assertEqual(result.json()["recommendations"][0]["courseId"], course_id)
                sent_courses = chat.call_args.args[1]
                self.assertTrue(all(set(item) == {"id", "title", "description", "credits", "level"} for item in sent_courses))
                self.assertNotIn(enrolled_id, [item["id"] for item in sent_courses])

                duplicate = '{"recommendations":[{"courseId":"' + course_id + '","reason":"x"},{"courseId":"' + course_id + '","reason":"y"}]}'
                with patch("ai_service.chat", return_value=duplicate) as chat:
                    invalid = client.post("/ai/recommend", headers=student, json={"interests": "web development"})
                self.assertEqual(invalid.status_code, 502)
                self.assertEqual(chat.call_count, 2)
                self.assertTrue(invalid.json()["type"].endswith("/ai-bad-response"))

                with patch("ai_service.vector", side_effect=ServiceError("AI_UNAVAILABLE", "AI service unavailable")):
                    updated = client.put(f"/courses/{course_id}", headers=admin, json={"title": "Updated AI Course", "description": "New description", "credits": 1, "level": "intermediate", "isElective": False})
                self.assertEqual(updated.status_code, 200, updated.text)
                self.assertEqual(client.get(f"/courses/{course_id}").json()["title"], "Updated AI Course")
        finally:
            settings.ai_mode, settings.openai_api_key = old_mode, old_key
            with SessionLocal() as db:
                student = db.scalar(select(Student).where(Student.email == student_email))
                if student is not None:
                    db.execute(delete(Enrollment).where(Enrollment.student_id == student.id))
                    db.execute(delete(User).where(User.student_id == student.id))
                    db.delete(student)
                db.execute(delete(Course).where(Course.id.in_([course_id, enrolled_id])))
                db.execute(delete(User).where(User.email == admin_email))
                db.commit()

    def test_demo_seed_is_repeatable(self):
        from sqlalchemy import func, select
        from config import settings
        from db import SessionLocal
        from models import Course, Enrollment, Lesson, LessonProgress, Student, User
        import seed_demo

        previous_password = os.environ.get("DEMO_STUDENT_PASSWORD")
        previous_seed_users = os.environ.get("SEED_DEMO_USERS")
        previous_dir = settings.video_dir
        os.environ["DEMO_STUDENT_PASSWORD"] = secrets.token_urlsafe(24)
        os.environ["SEED_DEMO_USERS"] = "true"
        with tempfile.TemporaryDirectory() as directory:
            settings.video_dir = directory
            try:
                seed_demo.main()
                with SessionLocal() as db:
                    first = (db.scalar(select(func.count(Course.id))), db.scalar(select(func.count(Student.id))), db.scalar(select(func.count(Lesson.id))))
                    for course_id, *_ in seed_demo.COURSES[:3]:
                        lessons = db.scalars(select(Lesson).where(Lesson.course_id == course_id)).all()
                        self.assertTrue(3 <= len(lessons) <= 5)
                        self.assertTrue(all(item.video_key for item in lessons))
                        self.assertEqual(sum(item.is_preview for item in lessons), 1)
                    for index in range(1, 4):
                        student = db.scalar(select(Student).where(Student.email == f"student{index}@example.test"))
                        self.assertIsNotNone(student)
                        self.assertIsNotNone(db.scalar(select(User).where(User.student_id == student.id, User.role == "student")))
                        if index <= 2:
                            self.assertIsNotNone(db.scalar(select(Enrollment).where(Enrollment.student_id == student.id, Enrollment.course_id == seed_demo.COURSES[index - 1][0])))
                        if index == 1:
                            completed = db.scalar(select(func.count(LessonProgress.lesson_id)).join(Lesson).where(LessonProgress.student_id == student.id, Lesson.course_id == seed_demo.COURSES[0][0]))
                            self.assertEqual(completed, 1)
                first_files = len(os.listdir(directory))
                seed_demo.main()
                with SessionLocal() as db:
                    second = (db.scalar(select(func.count(Course.id))), db.scalar(select(func.count(Student.id))), db.scalar(select(func.count(Lesson.id))))
                self.assertEqual(first, second)
                self.assertGreaterEqual(first[0], 12)
                self.assertGreaterEqual(first_files, 9)
                self.assertEqual(first_files, len(os.listdir(directory)))
            finally:
                settings.video_dir = previous_dir
                if previous_seed_users is None:
                    os.environ.pop("SEED_DEMO_USERS", None)
                else:
                    os.environ["SEED_DEMO_USERS"] = previous_seed_users
                if previous_password is None:
                    os.environ.pop("DEMO_STUDENT_PASSWORD", None)
                else:
                    os.environ["DEMO_STUDENT_PASSWORD"] = previous_password

    def test_websocket_ticket_is_single_use_and_broadcasts(self):
        from fastapi.testclient import TestClient
        from starlette.websockets import WebSocketDisconnect
        from db import SessionLocal
        from main import app
        from models import User
        from security import password_hash
        from config import settings

        marker = secrets.token_hex(8)
        email = f"admin-ws-{marker}@example.test"
        password = secrets.token_urlsafe(24)
        with SessionLocal() as db:
            db.add(User(email=email, password_hash=password_hash.hash(password), role="admin"))
            db.commit()
        with TestClient(app) as client:
            login = client.post("/auth/login", data={"username": email, "password": password})
            headers = {"Authorization": "Bearer " + login.json()["access_token"]}
            course_id = "ws-" + marker
            created = client.post("/courses", headers=headers, json={"id": course_id, "title": "WebSocket course", "description": "Test", "credits": 1, "level": "beginner"})
            self.assertEqual(created.status_code, 201)
            ticket = client.post("/ws/ticket", headers=headers).json()["ticket"]
            with client.websocket_connect(f"/ws?ticket={ticket}", headers={"Origin": settings.frontend_origin}) as socket:
                socket.send_json({"type": "ping"})
                self.assertEqual(socket.receive_json(), {"type": "pong"})
                self.assertEqual(client.post(f"/courses/{course_id}/like", headers=headers).status_code, 200)
                event = socket.receive_json()
                self.assertEqual(event["type"], "course.liked")
                self.assertEqual(event["courseId"], course_id)
                self.assertNotIn("email", event)
            with self.assertRaises(WebSocketDisconnect):
                with client.websocket_connect(f"/ws?ticket={ticket}", headers={"Origin": settings.frontend_origin}):
                    pass
            self.assertEqual(client.delete(f"/courses/{course_id}", headers=headers).status_code, 204)

    def test_registration_permissions_video_and_progress(self):
        from unittest.mock import patch

        from fastapi.testclient import TestClient
        from sqlalchemy.exc import SQLAlchemyError
        from sqlalchemy.orm import Session
        from db import SessionLocal
        from main import app
        from models import User
        from security import password_hash
        from config import settings

        marker = secrets.token_hex(8)
        admin_email = f"admin-{marker}@example.test"
        student_email = f"student-{marker}@example.test"
        password = secrets.token_urlsafe(24)
        with SessionLocal() as db:
            db.add(User(email=admin_email, password_hash=password_hash.hash(password), role="admin"))
            db.commit()
        client = TestClient(app)
        def token(email):
            response = client.post("/auth/login", data={"username": email, "password": password})
            self.assertEqual(response.status_code, 200)
            return {"Authorization": "Bearer " + response.json()["access_token"]}

        admin = token(admin_email)
        response = client.post("/auth/register", json={"name": "Test Student", "email": student_email, "password": password})
        self.assertEqual(response.status_code, 201, response.text)
        student_id = response.json()["studentId"]
        duplicate = client.post("/auth/register", json={"name": "Duplicate", "email": student_email.upper(), "password": password})
        self.assertEqual(duplicate.status_code, 409)
        student = token(student_email)
        course_id = "test-" + marker
        created = client.post("/courses", headers=admin, json={"id": course_id, "title": "Test course", "description": "Test", "credits": 1, "level": "beginner"})
        self.assertEqual(created.status_code, 201, created.text)
        self.assertEqual(client.put(f"/favorites/{course_id}").status_code, 401)
        self.assertEqual(client.put(f"/favorites/{course_id}", headers=student).status_code, 204)
        self.assertIn(course_id, [course["id"] for course in client.get("/favorites", headers=student).json()])
        self.assertEqual(client.delete(f"/favorites/{course_id}", headers=student).status_code, 204)
        self.assertEqual(client.post("/tags", json={"name": "test-tag"}).status_code, 401)
        self.assertEqual(client.post("/tags", headers=admin, json={"name": "test-tag"}).status_code, 201)
        self.assertEqual(client.put(f"/courses/{course_id}/tags", headers=admin, json={"tags": ["test-tag"]}).status_code, 200)
        self.assertIn(course_id, [course["id"] for course in client.get("/courses?tag=test-tag").json()])
        self.assertEqual(client.get("/courses/unknown-course/similar").status_code, 404)
        self.assertNotIn(course_id, [row["courseId"] for row in client.get(f"/courses/{course_id}/similar").json()])
        search = client.get("/search", headers=student, params={"q": "Test course"})
        self.assertEqual(search.status_code, 200, search.text)
        self.assertIn(course_id, [item["courseId"] for item in search.json()])
        bad_search = client.get("/search", headers=student, params={"q": "x"})
        self.assertEqual(bad_search.status_code, 422)
        enrolled = client.post("/enrollments", headers=student, json={"courseId": course_id, "studentId": student_id})
        self.assertEqual(enrolled.status_code, 201, enrolled.text)
        recommendations = client.post("/ai/recommend", headers=student, json={"interests": "verification course"})
        self.assertEqual(recommendations.status_code, 200, recommendations.text)
        self.assertNotIn(course_id, [row["courseId"] for row in recommendations.json()["recommendations"]])
        answer = client.post("/ai/ask", headers=student, json={"question": "verification course"})
        self.assertEqual(answer.status_code, 200)
        self.assertIn(course_id, [row["courseId"] for row in answer.json()["sources"]])
        query = 'query($id: ID!){ student(id:$id){ enrollments { id course { id title } progress { completedLessons totalLessons percent nextLessonId } } } }'
        graph = client.post("/graphql", headers=student, json={"query": query, "variables": {"id": str(student_id)}})
        self.assertNotIn("errors", graph.json())
        self.assertLessEqual(int(graph.headers["x-sql-queries"]), 6)
        self.assertEqual(client.post("/enrollments", headers=student, json={"courseId": course_id, "studentId": student_id}).status_code, 409)
        with tempfile.TemporaryDirectory() as videos:
            previous = settings.video_dir
            settings.video_dir = videos
            try:
                lesson = client.post(f"/courses/{course_id}/lessons", headers=admin, json={"title": "Test lesson", "durationSeconds": 30})
                self.assertEqual(lesson.status_code, 201, lesson.text)
                lesson_id = lesson.json()["id"]
                self.assertEqual(client.get(f"/courses/{course_id}/lessons").json(), [])
                self.assertEqual(client.put(f"/lessons/{lesson_id}/video", headers=admin, content=b"<html>invalid").status_code, 415)
                video = b"\x00\x00\x00\x18ftyp" + b"x" * 30
                self.assertEqual(client.put(f"/lessons/{lesson_id}/video", headers=admin, content=video).status_code, 200)
                original_files = set(os.listdir(videos))
                self.assertEqual(len(original_files), 1)
                with patch.object(Session, "commit", side_effect=SQLAlchemyError("simulated write failure")):
                    failed = client.put(f"/lessons/{lesson_id}/video", headers=admin, content=video)
                self.assertEqual(failed.status_code, 503)
                self.assertEqual(set(os.listdir(videos)), original_files)
                self.assertEqual(client.get(f"/lessons/{lesson_id}/video", headers=student).content, video)
                os.unlink(os.path.join(videos, next(iter(original_files))))
                with self.assertLogs("lessons", level="WARNING"):
                    missing = client.get(f"/lessons/{lesson_id}/video", headers=student)
                self.assertEqual(missing.status_code, 404)
                self.assertTrue(missing.json()["type"].endswith("/video-not-found"))
                self.assertEqual(client.put(f"/lessons/{lesson_id}/video", headers=admin, content=video).status_code, 200)
                public_item = client.get(f"/courses/{course_id}/lessons").json()[0]
                self.assertEqual(set(public_item), {"id", "position", "title", "durationSeconds", "isPreview"})
                public_graph = client.post("/graphql", json={"query": "query($id:ID!){course(id:$id){enrolledCount lessonsCount durationSeconds lessons{id title}}}", "variables": {"id": course_id}})
                self.assertNotIn("errors", public_graph.json())
                self.assertEqual(public_graph.json()["data"]["course"]["lessonsCount"], 1)
                partial = client.get(f"/lessons/{lesson_id}/video", headers={**student, "Range": "bytes=0-9"})
                self.assertEqual(partial.status_code, 206)
                self.assertEqual(partial.content, video[:10])
                self.assertEqual(client.put(f"/lessons/{lesson_id}/progress", headers=student, json={"completed": True}).status_code, 200)
                progress = client.get(f"/courses/{course_id}/progress", headers=student).json()
                self.assertEqual(progress["percent"], 100)
                self.assertEqual(client.delete(f"/enrollments/{enrolled.json()['id']}", headers=student).status_code, 204)
                self.assertEqual(client.delete(f"/courses/{course_id}", headers=admin).status_code, 204)
            finally:
                settings.video_dir = previous


if __name__ == "__main__":
    unittest.main()
