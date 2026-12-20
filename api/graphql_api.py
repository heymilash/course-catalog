"""Strawberry schema: a second entrance to the same catalog database."""
from collections import defaultdict
from datetime import datetime
from typing import Annotated

import strawberry
from fastapi import Depends
from graphql import GraphQLError
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from strawberry.dataloader import DataLoader
from strawberry.extensions import (
    DisableIntrospection,
    MaskErrors,
    MaxAliasesLimiter,
    QueryDepthLimiter,
)
from strawberry.fastapi import BaseContext, GraphQLRouter
from strawberry.permission import BasePermission
from strawberry.types import Info

import services
import realtime
from auth import can_access_student, get_optional_user
from config import settings
from db import get_db
from models import Course, Enrollment, Lesson, LessonProgress, Student, User


def check_limit(limit: int) -> int:
    if not 1 <= limit <= 100:
        raise GraphQLError("limit must be between 1 and 100")
    return limit


def parse_id(value: strawberry.ID) -> int:
    try:
        return int(value)
    except ValueError:
        raise GraphQLError(f"Invalid ID: {value!r}") from None


def should_mask(error: GraphQLError) -> bool:
    original = error.original_error
    return original is not None and not isinstance(original, GraphQLError)


def batch_loader(db: Session, column, many: bool = False) -> DataLoader:
    """One result per key, in key order, including missing keys."""
    model = column.class_

    async def load(keys: list) -> list:
        rows = db.scalars(select(model).where(column.in_(keys)).order_by(model.id)).all()
        groups = defaultdict(list)
        for row in rows:
            groups[getattr(row, column.key)].append(row)
        if many:
            return [groups[key] for key in keys]
        return [groups[key][0] if groups[key] else None for key in keys]

    return DataLoader(load_fn=load)


class Context(BaseContext):
    """Session and loader caches live for exactly one request."""
    def __init__(self, db: Session, user: User | None):
        super().__init__()
        self.db = db
        self.user = user
        self.course = batch_loader(db, Course.id)
        self.student = batch_loader(db, Student.id)
        self.enrollments_of_course = batch_loader(db, Enrollment.course_id, many=True)
        self.enrollments_of_student = batch_loader(db, Enrollment.student_id, many=True)
        self.progress = DataLoader(load_fn=self.load_progress)
        self.public_lessons = DataLoader(load_fn=self.load_public_lessons)
        self.enrolled_counts = DataLoader(load_fn=self.load_enrolled_counts)

    async def load_public_lessons(self, keys):
        rows = self.db.scalars(select(Lesson).where(Lesson.course_id.in_(keys), Lesson.video_key.is_not(None)).order_by(Lesson.position, Lesson.id)).all()
        grouped = defaultdict(list)
        for row in rows:
            grouped[row.course_id].append(row)
        return [grouped[key] for key in keys]

    async def load_enrolled_counts(self, keys):
        rows = self.db.execute(select(Enrollment.course_id, func.count(Enrollment.id)).where(Enrollment.course_id.in_(keys)).group_by(Enrollment.course_id)).all()
        counts = dict(rows)
        return [counts.get(key, 0) for key in keys]

    async def load_progress(self, keys):
        course_ids = {course_id for course_id, _ in keys}
        student_ids = {student_id for _, student_id in keys}
        lessons = self.db.scalars(select(Lesson).where(Lesson.course_id.in_(course_ids), Lesson.video_key.is_not(None)).order_by(Lesson.position, Lesson.id)).all()
        marks = self.db.execute(select(LessonProgress.student_id, LessonProgress.lesson_id).where(LessonProgress.student_id.in_(student_ids), LessonProgress.lesson_id.in_([lesson.id for lesson in lessons]))).all()
        completed = set(marks)
        grouped = defaultdict(list)
        for lesson in lessons:
            grouped[lesson.course_id].append(lesson)
        result = []
        for course_id, student_id in keys:
            items = grouped[course_id]
            done = [item for item in items if (student_id, item.id) in completed]
            next_id = next((str(item.id) for item in items if (student_id, item.id) not in completed), None)
            result.append(ProgressType(completed_lessons=len(done), total_lessons=len(items),
                                       percent=len(done) * 100 // len(items) if items else 0,
                                       next_lesson_id=next_id))
        return result


def get_context(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User | None, Depends(get_optional_user)],
) -> Context:
    return Context(db, user)


class IsAuthenticated(BasePermission):
    message = "Authentication required"

    def has_permission(self, source, info: Info, **kwargs) -> bool:
        return info.context.user is not None


class IsAdmin(BasePermission):
    message = "Admin role required"

    def has_permission(self, source, info: Info, **kwargs) -> bool:
        user = info.context.user
        return user is not None and user.role == "admin"


class IsSelfOrAdmin(BasePermission):
    message = "Not allowed to read this field"

    def has_permission(self, source, info: Info, **kwargs) -> bool:
        user = info.context.user
        return user is not None and can_access_student(user, int(source.id))


@strawberry.type(name="User")
class UserType:
    id: strawberry.ID
    email: str
    role: str


@strawberry.type(name="Course")
class CourseType:
    id: strawberry.ID
    title: str
    description: str
    credits: int
    is_elective: bool
    likes: int
    level: str

    @strawberry.field
    async def enrolled_count(self, info: Info) -> int:
        return await info.context.enrolled_counts.load(str(self.id))

    @strawberry.field
    async def lessons(self, info: Info) -> list["PublicLesson"]:
        return await info.context.public_lessons.load(str(self.id))

    @strawberry.field
    async def lessons_count(self, info: Info) -> int:
        return len(await info.context.public_lessons.load(str(self.id)))

    @strawberry.field
    async def duration_seconds(self, info: Info) -> int:
        return sum(item.duration_seconds for item in await info.context.public_lessons.load(str(self.id)))

    @strawberry.field(permission_classes=[IsAdmin])
    async def enrollments(self, info: Info) -> list["EnrollmentType"]:
        return await info.context.enrollments_of_course.load(self.id)


@strawberry.type(name="Lesson")
class PublicLesson:
    id: strawberry.ID
    position: int
    title: str
    duration_seconds: int
    is_preview: bool


@strawberry.type(name="Student")
class StudentType:
    id: strawberry.ID
    name: str
    email: str | None = strawberry.field(permission_classes=[IsSelfOrAdmin])

    @strawberry.field
    async def enrollments(self, info: Info) -> list["EnrollmentType"]:
        if info.context.user is None or not can_access_student(info.context.user, int(self.id)):
            raise GraphQLError("Not allowed to read this field")
        return await info.context.enrollments_of_student.load(int(self.id))


@strawberry.type(name="Enrollment")
class EnrollmentType:
    id: strawberry.ID
    enrolled_at: datetime
    course_id: strawberry.Private[str]
    student_id: strawberry.Private[int]

    @strawberry.field
    async def course(self, info: Info) -> CourseType:
        return await info.context.course.load(self.course_id)

    @strawberry.field
    async def student(self, info: Info) -> StudentType:
        return await info.context.student.load(self.student_id)

    @strawberry.field
    async def progress(self, info: Info) -> "ProgressType":
        user = info.context.user
        if user is None or not can_access_student(user, self.student_id):
            raise GraphQLError("Not allowed to read progress")
        return await info.context.progress.load((self.course_id, self.student_id))


@strawberry.type(name="Progress")
class ProgressType:
    completed_lessons: int
    total_lessons: int
    percent: int
    next_lesson_id: strawberry.ID | None


@strawberry.type
class Query:
    @strawberry.field(permission_classes=[IsAuthenticated])
    def me(self, info: Info) -> UserType:
        return info.context.user

    @strawberry.field
    def courses(self, info: Info, is_elective: bool | None = None,
                limit: int = 20) -> list[CourseType]:
        statement = select(Course).order_by(Course.likes.desc(), Course.id).limit(check_limit(limit))
        if is_elective is not None:
            statement = statement.where(Course.is_elective == is_elective)
        return info.context.db.scalars(statement).all()

    @strawberry.field
    def course(self, info: Info, id: strawberry.ID) -> CourseType | None:
        return info.context.db.get(Course, id)

    @strawberry.field(permission_classes=[IsAdmin])
    def students(self, info: Info, limit: int = 20) -> list[StudentType]:
        return info.context.db.scalars(select(Student).order_by(Student.id).limit(check_limit(limit))).all()

    @strawberry.field
    def student(self, info: Info, id: strawberry.ID) -> StudentType | None:
        student_id = parse_id(id)
        if info.context.user is None or not can_access_student(info.context.user, student_id):
            raise GraphQLError("Not allowed to read this student")
        return info.context.db.get(Student, student_id)

    @strawberry.field(permission_classes=[IsAdmin])
    def enrollments(self, info: Info, limit: int = 20) -> list[EnrollmentType]:
        return info.context.db.scalars(select(Enrollment).order_by(Enrollment.id).limit(check_limit(limit))).all()


@strawberry.type
class UserError:
    code: str
    message: str


@strawberry.input
class EnrollInput:
    course_id: strawberry.ID
    student_id: strawberry.ID


@strawberry.type
class EnrollPayload:
    enrollment: EnrollmentType | None = None
    user_errors: list[UserError] = strawberry.field(default_factory=list)


@strawberry.type
class LikePayload:
    course: CourseType | None = None
    user_errors: list[UserError] = strawberry.field(default_factory=list)


def as_user_errors(error: services.ServiceError) -> list[UserError]:
    return [UserError(code=error.code, message=error.message)]


@strawberry.type
class Mutation:
    @strawberry.mutation
    def enroll(self, info: Info, input: EnrollInput) -> EnrollPayload:
        if info.context.user is None or not can_access_student(info.context.user, parse_id(input.student_id)):
            raise GraphQLError("Not allowed to enroll this student")
        try:
            enrollment = services.enroll(info.context.db, input.course_id, parse_id(input.student_id))
        except services.ServiceError as error:
            return EnrollPayload(user_errors=as_user_errors(error))
        info.context.enrollments_of_course.clear_all()
        info.context.enrollments_of_student.clear_all()
        count = info.context.db.scalar(select(func.count(Enrollment.id)).where(Enrollment.course_id == input.course_id))
        realtime.publish({"type": "enrollment.created", "courseId": str(input.course_id), "enrolled": count})
        return EnrollPayload(enrollment=enrollment)

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def like_course(self, info: Info, id: strawberry.ID) -> LikePayload:
        try:
            course = services.like_course(info.context.db, id)
        except services.ServiceError as error:
            return LikePayload(user_errors=as_user_errors(error))
        info.context.course.clear_all()
        realtime.publish({"type": "course.liked", "courseId": str(id), "likes": course.likes})
        return LikePayload(course=course)


extensions = [
    QueryDepthLimiter(max_depth=5),
    MaxAliasesLimiter(max_alias_count=10),
    MaskErrors(should_mask_error=should_mask),
]
if settings.env == "production" or not settings.graphql_introspection:
    extensions.append(DisableIntrospection())

schema = strawberry.Schema(query=Query, mutation=Mutation, extensions=extensions)
graphql_app = GraphQLRouter(schema, context_getter=get_context)
