"""Exercise persistent video backups only against a disposable PostgreSQL DB."""
import os
import secrets
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

TEST_URL = os.environ.get("CATALOG_TEST_DATABASE_URL")
if TEST_URL:
    os.environ["DATABASE_URL"] = TEST_URL
    os.environ.setdefault("SECRET_KEY", secrets.token_urlsafe(48))


@unittest.skipUnless(TEST_URL, "Requires a disposable migrated database")
class VideoBackupIntegration(unittest.TestCase):
    def test_upload_recovery_ranges_rollback_and_delete(self):
        from fastapi.testclient import TestClient
        from sqlalchemy import delete, func, select
        from sqlalchemy.exc import SQLAlchemyError
        from sqlalchemy.orm import Session
        from config import settings
        from db import SessionLocal
        from main import app
        from models import Course, User, VideoChunk
        from security import password_hash
        from video_backup import CHUNK_BYTES, restore_missing

        marker = secrets.token_hex(8)
        email = f"backup-{marker}@example.test"
        password = secrets.token_urlsafe(24)
        course_id = f"backup-{marker}"
        old_dir, old_mode = settings.video_dir, settings.video_persist_postgres
        with SessionLocal() as db:
            db.add(User(email=email, password_hash=password_hash.hash(password), role="admin"))
            db.commit()
        try:
            with tempfile.TemporaryDirectory() as directory, TestClient(app) as client:
                settings.video_dir, settings.video_persist_postgres = directory, True
                login = client.post('/auth/login', data={'username': email, 'password': password})
                self.assertEqual(login.status_code, 200)
                admin = {'Authorization': 'Bearer ' + login.json()['access_token']}
                course = client.post('/courses', headers=admin, json={'id': course_id, 'title': 'Backup Test Course', 'description': '', 'credits': 1, 'level': 'beginner'})
                self.assertEqual(course.status_code, 201, course.text)
                lesson = client.post(f'/courses/{course_id}/lessons', headers=admin, json={'title': 'Backup test lesson', 'durationSeconds': 5})
                self.assertEqual(lesson.status_code, 201)
                lesson_id = lesson.json()['id']
                original = b'\x00\x00\x00\x18ftyp' + b'x' * (CHUNK_BYTES + 29)
                replacement = b'\x00\x00\x00\x18ftyp' + b'y' * (CHUNK_BYTES + 29)
                self.assertEqual(client.put(f'/lessons/{lesson_id}/video', headers=admin, content=original).status_code, 200)
                with SessionLocal() as db:
                    self.assertEqual(db.scalar(select(func.count()).select_from(VideoChunk).where(VideoChunk.lesson_id == lesson_id)), 2)
                with patch.object(Session, 'commit', side_effect=SQLAlchemyError('simulated failure')):
                    self.assertEqual(client.put(f'/lessons/{lesson_id}/video', headers=admin, content=replacement).status_code, 503)
                files = list(Path(directory).iterdir())
                self.assertEqual(len(files), 1)
                files[0].unlink()
                with SessionLocal() as db:
                    restored, _ = restore_missing(db, Path(directory))
                    self.assertEqual(restored, 1)
                restored = client.get(f'/lessons/{lesson_id}/video', headers=admin)
                self.assertEqual(restored.status_code, 200)
                self.assertEqual(restored.content, original)
                partial = client.get(f'/lessons/{lesson_id}/video', headers={**admin, 'Range':'bytes=5-15'})
                self.assertEqual((partial.status_code, partial.content), (206, original[5:16]))
                self.assertEqual(client.get(f'/lessons/{lesson_id}/video').status_code, 401)
                self.assertEqual(client.delete(f'/lessons/{lesson_id}', headers=admin).status_code, 204)
                with SessionLocal() as db:
                    self.assertEqual(db.scalar(select(func.count()).select_from(VideoChunk).where(VideoChunk.lesson_id == lesson_id)), 0)
        finally:
            settings.video_dir, settings.video_persist_postgres = old_dir, old_mode
            with SessionLocal() as db:
                db.execute(delete(Course).where(Course.id == course_id))
                db.execute(delete(User).where(User.email == email))
                db.commit()
