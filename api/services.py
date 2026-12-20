"""Application rules shared by REST and GraphQL; no transport-specific errors."""
from collections import defaultdict, deque
from threading import Lock
from time import monotonic
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from models import Course, Enrollment, Student, User

CONSTRAINT_ERRORS = {
    "students_email_key": ("EMAIL_TAKEN", "Student with this email already exists"),
    "users_email_key": ("EMAIL_TAKEN", "User with this email already exists"),
    "courses_pkey": ("COURSE_ID_TAKEN", "Course ID already exists"),
    "enrollments_course_id_student_id_key": (
        "ALREADY_ENROLLED", "Student is already enrolled in this course"
    ),
    "enrollments_course_id_fkey": ("COURSE_NOT_FOUND", "Course not found"),
    "enrollments_student_id_fkey": ("STUDENT_NOT_FOUND", "Student not found"),
}


class ServiceError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


class SlidingWindowLimiter:
    """In-process limit for one API worker. Return retry seconds or None."""
    def __init__(self, limit: int, window_seconds: int):
        self.limit = limit
        self.window_seconds = window_seconds
        self._entries = defaultdict(deque)
        self._lock = Lock()

    def reserve(self, key):
        now = monotonic()
        with self._lock:
            entries = self._entries[key]
            while entries and entries[0] <= now - self.window_seconds:
                entries.popleft()
            if len(entries) >= self.limit:
                return max(1, int(self.window_seconds - now + entries[0]) + 1)
            entries.append(now)
        return None

    def clear(self, key):
        with self._lock:
            self._entries.pop(key, None)

    def clear_all(self):
        with self._lock:
            self._entries.clear()


def commit(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        known = CONSTRAINT_ERRORS.get(exc.orig.diag.constraint_name)
        if known is None:
            raise
        raise ServiceError(*known) from exc


def create_student(db: Session, name: str, email: str) -> Student:
    if len(name.strip()) < 2:
        raise ServiceError("INVALID_NAME", "Name must have at least 2 characters")
    student = Student(name=name, email=email)
    db.add(student)
    commit(db)
    return student


def register(db: Session, name: str, email: str, password_hash: str) -> User:
    """Create both records atomically; a failed flush rolls everything back."""
    student = Student(name=name, email=email.lower())
    db.add(student)
    try:
        db.flush()
        user = User(email=email.lower(), password_hash=password_hash,
                    role="student", student_id=student.id)
        db.add(user)
        commit(db)
    except IntegrityError as exc:
        db.rollback()
        constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
        if constraint in ("students_email_key", "users_email_key"):
            raise ServiceError("EMAIL_TAKEN", "Email already in use") from exc
        raise
    return user


def enroll(db: Session, course_id: str, student_id: int) -> Enrollment:
    enrollment = Enrollment(course_id=course_id, student_id=student_id)
    db.add(enrollment)
    commit(db)
    return enrollment


def cancel_enrollment(db: Session, enrollment: Enrollment) -> None:
    db.delete(enrollment)
    commit(db)


def create_course(db: Session, values: dict) -> Course:
    course = Course(**values)
    db.add(course)
    commit(db)
    try:
        from ai_service import update_embedding
        update_embedding(db, course)
    except Exception:
        db.rollback()  # Course save must survive an embedding provider failure.
    return course


def update_course(db: Session, course: Course, values: dict) -> Course:
    for key, value in values.items():
        setattr(course, key, value)
    commit(db)
    try:
        from ai_service import update_embedding
        update_embedding(db, course)
    except Exception:
        db.rollback()
    return course


def delete_course(db: Session, course: Course) -> None:
    db.delete(course)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
        if constraint == "enrollments_course_id_fkey":
            raise ServiceError("COURSE_HAS_ENROLLMENTS", "Course has enrollments") from exc
        raise


def like_course(db: Session, course_id: str) -> Course:
    statement = (
        update(Course)
        .where(Course.id == course_id)
        .values(likes=Course.likes + 1)
        .returning(Course)
    )
    course = db.scalars(statement).one_or_none()
    if course is None:
        raise ServiceError("COURSE_NOT_FOUND", "Course not found")
    commit(db)
    return course
