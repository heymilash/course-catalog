from typing import Annotated, Literal
import asyncio

from fastapi import Depends, FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

import admin_users
import auth
import counter
import problem
import services
import lessons
import realtime
import ai_routes
import favorites
import tags
import similar
import log_safety
from auth import AdminUser, CurrentUser, can_access_student
from config import settings

from db import get_db
from graphql_api import graphql_app
from models import Course, CourseTag, Enrollment, Lesson, Student, Tag
from schemas import (
    CourseOut,
    CourseIn,
    CourseUpdate,
    CourseStats,
    EnrollmentDetail,
    EnrollmentIn,
    EnrollmentOut,
    StudentIn,
    StudentOut,
    UserOut,
)

app = FastAPI(title="Course Catalog API", docs_url=None if settings.env == "production" else "/docs",
              redoc_url=None if settings.env == "production" else "/redoc",
              openapi_url=None if settings.env == "production" else "/openapi.json")
problem.install(app)
counter.install(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Range"],
    expose_headers=["X-Total-Count", "X-SQL-Queries"],
)

SessionDep = Annotated[Session, Depends(get_db)]
app.include_router(auth.router)
app.include_router(admin_users.router)
app.include_router(lessons.router)
app.include_router(realtime.router)
app.include_router(ai_routes.router)
app.include_router(favorites.router)
app.include_router(tags.router)
app.include_router(similar.router)
app.include_router(graphql_app, prefix="/graphql")


@app.on_event("startup")
async def setup_realtime():
    log_safety.install()
    realtime.set_event_loop(asyncio.get_running_loop())


def publish_enrollment_count(db, course_id: str, event_type: str):
    count = db.scalar(select(func.count(Enrollment.id)).where(Enrollment.course_id == course_id))
    realtime.publish({"type": event_type, "courseId": course_id, "enrolled": count})

@app.get("/health")
def health(db: SessionDep):
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        raise HTTPException(503, "Database unavailable") from None
    return {"status": "ok"}


@app.get("/me", response_model=UserOut)
def me(user: CurrentUser):
    return user


def pagination(
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> dict[str, int]:
    return {"offset": (page - 1) * page_size, "limit": page_size}


@app.get("/courses", response_model=list[CourseOut])
def list_courses(
    db: SessionDep,
    response: Response,
    is_elective: bool | None = None,
    level: Literal["beginner", "intermediate", "advanced"] | None = None,
    sort: Literal["popular", "title"] = "popular",
    q: str | None = None,
    tag: str | None = None,
    p: dict[str, int] = Depends(pagination),
):
    stmt = select(Course)
    if is_elective is not None:
        stmt = stmt.where(Course.is_elective == is_elective)
    if level is not None:
        stmt = stmt.where(Course.level == level)
    if q is not None:
        stmt = stmt.where(Course.title.icontains(q, autoescape=True))
    if tag is not None:
        stmt = stmt.join(CourseTag).join(Tag).where(Tag.name == tag)
    response.headers["X-Total-Count"] = str(db.scalar(select(func.count()).select_from(stmt.subquery())))
    if sort == "title":
        stmt = stmt.order_by(Course.title, Course.id)
    else:
        stmt = stmt.order_by(Course.likes.desc(), Course.id)
    stmt = stmt.limit(p["limit"]).offset(p["offset"])
    courses = db.scalars(stmt).all()
    ids = [course.id for course in courses]
    lesson_counts = select(Lesson.course_id.label("id"), func.count(Lesson.id).label("count"), func.sum(Lesson.duration_seconds).label("duration")).where(Lesson.video_key.is_not(None)).group_by(Lesson.course_id).subquery()
    enrollment_counts = select(Enrollment.course_id.label("id"), func.count(Enrollment.id).label("count")).group_by(Enrollment.course_id).subquery()
    tag_counts = select(CourseTag.course_id.label("id"), func.array_agg(Tag.name).label("names")).join(Tag).group_by(CourseTag.course_id).subquery()
    extra = select(Course.id, lesson_counts.c.count, lesson_counts.c.duration, enrollment_counts.c.count, tag_counts.c.names).outerjoin(lesson_counts, lesson_counts.c.id == Course.id).outerjoin(enrollment_counts, enrollment_counts.c.id == Course.id).outerjoin(tag_counts, tag_counts.c.id == Course.id).where(Course.id.in_(ids))
    grouped = {row[0]: row[1:] for row in db.execute(extra).all()} if ids else {}
    for course in courses:
        count, duration, enrolled, names = grouped[course.id]
        course.lessons_count, course.duration_seconds, course.enrolled_count = count or 0, duration or 0, enrolled or 0
        course.tags = sorted(names or [])
    return courses


@app.get("/courses/{course_id}", response_model=CourseOut)
def get_course(course_id: str, db: SessionDep):
    course = db.get(Course, course_id)
    if course is None:
        raise services.ServiceError("COURSE_NOT_FOUND", "Course not found")
    course.tags = db.scalars(select(Tag.name).join(CourseTag).where(CourseTag.course_id == course_id).order_by(Tag.name)).all()
    course.lessons_count, course.duration_seconds = db.execute(select(func.count(Lesson.id), func.coalesce(func.sum(Lesson.duration_seconds), 0)).where(Lesson.course_id == course_id, Lesson.video_key.is_not(None))).one()
    course.enrolled_count = db.scalar(select(func.count(Enrollment.id)).where(Enrollment.course_id == course_id))
    return course


@app.post("/courses", response_model=CourseOut, status_code=201)
def create_course(data: CourseIn, db: SessionDep, user: AdminUser):
    return services.create_course(db, data.model_dump())


@app.put("/courses/{course_id}", response_model=CourseOut)
def update_course(course_id: str, data: CourseUpdate, db: SessionDep, user: AdminUser):
    course = db.get(Course, course_id)
    if course is None:
        raise services.ServiceError("COURSE_NOT_FOUND", "Course not found")
    course = services.update_course(db, course, data.model_dump())
    realtime.publish({"type": "course.updated", "courseId": course_id})
    return course


@app.delete("/courses/{course_id}", status_code=204)
def delete_course(course_id: str, db: SessionDep, user: AdminUser):
    course = db.get(Course, course_id)
    if course is None:
        raise services.ServiceError("COURSE_NOT_FOUND", "Course not found")
    keys = db.scalars(select(Lesson.video_key).where(Lesson.course_id == course_id)).all()
    services.delete_course(db, course)
    for key in keys:
        lessons.remove_file(key)
    realtime.publish({"type": "course.deleted", "courseId": course_id})


@app.post("/courses/{course_id}/like", response_model=CourseOut)
def like_course(course_id: str, db: SessionDep, user: CurrentUser):
    course = services.like_course(db, course_id)
    realtime.publish({"type": "course.liked", "courseId": course_id, "likes": course.likes})
    return course


@app.post("/students", response_model=StudentOut, status_code=201)
def create_student(data: StudentIn, db: SessionDep, user: AdminUser):
    return services.create_student(db, data.name, data.email)


@app.post("/enrollments", response_model=EnrollmentOut, status_code=201)
def create_enrollment(data: EnrollmentIn, db: SessionDep, user: CurrentUser):
    if not can_access_student(user, data.student_id):
        raise HTTPException(403, "You can enroll only yourself")
    result = services.enroll(db, data.course_id, data.student_id)
    publish_enrollment_count(db, data.course_id, "enrollment.created")
    return result


def enrollment_details():
    return (
        select(
            Enrollment.id,
            Enrollment.course_id,
            Course.title.label("course_title"),
            Enrollment.student_id,
            Student.name.label("student_name"),
            Enrollment.enrolled_at,
        )
        .join(Enrollment.course)
        .join(Enrollment.student)
        .order_by(Enrollment.id)
    )


@app.get("/enrollments", response_model=list[EnrollmentDetail])
def list_enrollments(db: SessionDep, _: AdminUser):
    return db.execute(enrollment_details()).all()


@app.delete("/enrollments/{enrollment_id}", status_code=204)
def cancel_enrollment(enrollment_id: int, db: SessionDep, user: CurrentUser):
    enrollment = db.get(Enrollment, enrollment_id)
    if enrollment is None:
        raise services.ServiceError("ENROLLMENT_NOT_FOUND", "Enrollment not found")
    if not can_access_student(user, enrollment.student_id):
        raise HTTPException(403, "Not allowed")
    course_id = enrollment.course_id
    services.cancel_enrollment(db, enrollment)
    publish_enrollment_count(db, course_id, "enrollment.deleted")


@app.get("/students/{student_id}", response_model=StudentOut)
def get_student(student_id: int, db: SessionDep, user: CurrentUser):
    if not can_access_student(user, student_id):
        raise HTTPException(403, "Not allowed")
    student = db.get(Student, student_id)
    if student is None:
        raise services.ServiceError("STUDENT_NOT_FOUND", "Student not found")
    return student


@app.get("/students/{student_id}/enrollments", response_model=list[EnrollmentDetail])
def list_student_enrollments(student_id: int, db: SessionDep, user: CurrentUser):
    if not can_access_student(user, student_id):
        raise HTTPException(403, "Not allowed")
    if db.get(Student, student_id) is None:
        raise services.ServiceError("STUDENT_NOT_FOUND", "Student not found")
    statement = enrollment_details().where(Enrollment.student_id == student_id)
    return db.execute(statement).all()


@app.get("/stats/courses", response_model=list[CourseStats])
def course_stats(db: SessionDep):
    enrolled = func.count(Enrollment.id).label("enrolled")
    stmt = (
        select(Course.id.label("course_id"), enrolled)
        .outerjoin(Course.enrollments)
        .group_by(Course.id)
        .order_by(enrolled.desc(), Course.id)
    )
    return db.execute(stmt).all()
