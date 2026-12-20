"""Idempotent development data; no real credentials are embedded in the repository."""
import os
from pathlib import Path
import shutil
from uuid import uuid4

from sqlalchemy import select
from ai_service import update_embedding
from config import settings
from db import SessionLocal
from models import Course, Enrollment, Lesson, LessonProgress, Student, User
from security import password_hash
from video_backup import replace_backup

COURSES = [
    ("modern-frontend", "Modern Frontend", "React and Next.js interfaces", "intermediate"),
    ("backend-fastapi", "Backend with FastAPI", "Build Python web APIs", "intermediate"),
    ("databases-postgresql", "PostgreSQL Databases", "Relational data and queries", "beginner"),
    ("api-design", "API Design", "REST and GraphQL services", "beginner"),
    ("web-security", "Web Security", "Protect web applications", "intermediate"),
    ("ai-integration", "AI Integration", "Recommendations and semantic search", "advanced"),
    ("typescript-basics", "TypeScript Basics", "Types for JavaScript applications", "beginner"),
    ("responsive-design", "Responsive Design", "Accessible layouts across screens", "beginner"),
    ("python-async", "Async Python", "Concurrency for network applications", "advanced"),
    ("data-modeling", "Data Modeling", "Design relational schemas", "intermediate"),
    ("software-testing", "Software Testing", "Automated verification and quality", "intermediate"),
    ("docker-foundations", "Docker Foundations", "Containers and deployment", "beginner"),
]


def main():
    if settings.env != "development" and os.environ.get("SEED_SAMPLE_CONTENT", "false").strip().lower() != "true":
        return
    password = os.environ.get("DEMO_STUDENT_PASSWORD", "")
    seed_demo_users = settings.env == "development" and os.environ.get("SEED_DEMO_USERS", "false").strip().lower() == "true"
    if password and not 15 <= len(password) <= 128:
        raise SystemExit("DEMO_STUDENT_PASSWORD must contain 15 to 128 characters")
    sample = Path(__file__).parent / "seed" / "sample.mp4"
    directory = Path(settings.video_dir)
    directory.mkdir(parents=True, exist_ok=True)
    with SessionLocal() as db:
        for i, (id, title, description, level) in enumerate(COURSES):
            if db.get(Course, id) is None:
                db.add(Course(id=id, title=title, description=description, credits=4,
                              is_elective=i % 3 == 0, likes=0, level=level))
        db.commit()
        for i in (range(1, 9) if seed_demo_users else ()):
            email = f"student{i}@example.test"
            student = db.scalar(select(Student).where(Student.email == email))
            if student is None:
                student = Student(name=f"Demo Student {i}", email=email)
                db.add(student)
                db.flush()
            if password and i <= 3 and db.scalar(select(User).where(User.email == email)) is None:
                db.add(User(email=email, password_hash=password_hash.hash(password), role="student", student_id=student.id))
            if i <= 2 and db.scalar(select(Enrollment).where(Enrollment.student_id == student.id,
                                                             Enrollment.course_id == COURSES[i - 1][0])) is None:
                db.add(Enrollment(student_id=student.id, course_id=COURSES[i - 1][0]))
        db.commit()
        for course_id, *_ in COURSES[:3]:
            for position in range(1, 4):
                lesson = db.scalar(select(Lesson).where(Lesson.course_id == course_id, Lesson.position == position))
                if lesson is None:
                    lesson = Lesson(course_id=course_id, position=position, title=f"Lesson {position}",
                                    description="Demo lesson", duration_seconds=5, is_preview=position == 1)
                    db.add(lesson)
                    db.flush()
                if sample.is_file() and not lesson.video_key:
                    key = f"{uuid4()}.mp4"
                    shutil.copyfile(sample, directory / key)
                    lesson.video_key, lesson.video_type, lesson.video_size = key, "mp4", sample.stat().st_size
                    if settings.video_persist_postgres:
                        replace_backup(db, lesson.id, directory / key)
                elif sample.is_file() and lesson.video_key and not settings.video_persist_postgres and not (directory / Path(lesson.video_key).name).exists():
                    shutil.copyfile(sample, directory / Path(lesson.video_key).name)
        db.commit()
        student = db.scalar(select(Student).where(Student.email == "student1@example.test"))
        first = db.scalar(select(Lesson).where(Lesson.course_id == COURSES[0][0]).order_by(Lesson.position))
        if seed_demo_users and student and first and db.get(LessonProgress, (student.id, first.id)) is None:
            db.add(LessonProgress(student_id=student.id, lesson_id=first.id))
            db.commit()
        for course in db.scalars(select(Course)).all():
            try:
                update_embedding(db, course)
            except Exception:
                db.rollback()


if __name__ == "__main__":
    main()
