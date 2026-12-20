"""Lesson metadata, private streamed video, and completion progress."""
from pathlib import Path
from uuid import uuid4
import logging
import re

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import ConfigDict, Field
from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert

from auth import AdminUser, CurrentUser, SessionDep, get_optional_user
from config import settings
from models import Course, Enrollment, Lesson, LessonProgress, VideoChunk
from schemas import CamelModel
from services import ServiceError
from problem import problem
from video_backup import replace_backup

router = APIRouter(tags=["lessons"])
logger = logging.getLogger(__name__)


class LessonInput(CamelModel):
    model_config = ConfigDict(alias_generator=lambda s: s.split("_")[0] + "".join(x.title() for x in s.split("_")[1:]),
                              validate_by_name=True, validate_by_alias=True, extra="forbid")
    title: str = Field(min_length=3, max_length=120)
    description: str = Field(default="", max_length=2000)
    duration_seconds: int = Field(ge=1, le=21600)
    position: int | None = Field(default=None, ge=1)
    is_preview: bool = False


class ProgressInput(CamelModel):
    completed: bool


def published(lesson: Lesson, user):
    return lesson.video_key is not None or (user is not None and user.role == "admin")


def lookup(db, lesson_id, user):
    lesson = db.get(Lesson, lesson_id)
    if lesson is None or not published(lesson, user):
        raise ServiceError("LESSON_NOT_FOUND", "Lesson not found")
    return lesson


def enrolled(db, user, course_id):
    return bool(user.student_id and db.scalar(select(Enrollment.id).where(
        Enrollment.student_id == user.student_id, Enrollment.course_id == course_id)))


def allowed(db, user, lesson):
    return user.role == "admin" or lesson.is_preview or enrolled(db, user, lesson.course_id)


def present(lesson, admin=False, detail=False):
    result = {"id": lesson.id, "position": lesson.position,
              "title": lesson.title, "durationSeconds": lesson.duration_seconds, "isPreview": lesson.is_preview}
    if detail or admin:
        result["courseId"] = lesson.course_id
        result["description"] = lesson.description
    if admin:
        result.update(hasVideo=lesson.video_key is not None, videoType=lesson.video_type, videoSize=lesson.video_size)
    return result


@router.get("/courses/{course_id}/lessons")
def list_lessons(course_id: str, db: SessionDep, user=Depends(get_optional_user)):
    if db.get(Course, course_id) is None:
        raise ServiceError("COURSE_NOT_FOUND", "Course not found")
    admin = user is not None and user.role == "admin"
    stmt = select(Lesson).where(Lesson.course_id == course_id)
    if not admin:
        stmt = stmt.where(Lesson.video_key.is_not(None))
    return [present(row, admin=admin) for row in db.scalars(stmt.order_by(Lesson.position, Lesson.id))]


@router.post("/courses/{course_id}/lessons", status_code=201)
def create_lesson(course_id: str, data: LessonInput, db: SessionDep, user: AdminUser):
    if db.get(Course, course_id) is None:
        raise ServiceError("COURSE_NOT_FOUND", "Course not found")
    values = data.model_dump()
    if values["position"] is None:
        values["position"] = (db.scalar(select(func.max(Lesson.position)).where(Lesson.course_id == course_id)) or 0) + 1
    lesson = Lesson(course_id=course_id, **values)
    db.add(lesson)
    db.commit()
    return present(lesson, admin=True)


@router.get("/lessons/{lesson_id}")
def get_lesson(lesson_id: int, db: SessionDep, user: CurrentUser):
    lesson = lookup(db, lesson_id, user)
    if not allowed(db, user, lesson):
        raise HTTPException(403, "Not allowed")
    return present(lesson, admin=user.role == "admin", detail=True)


@router.put("/lessons/{lesson_id}")
def update_lesson(lesson_id: int, data: LessonInput, db: SessionDep, user: AdminUser):
    lesson = lookup(db, lesson_id, user)
    for key, value in data.model_dump(exclude_none=True).items():
        setattr(lesson, key, value)
    db.commit()
    return present(lesson, admin=True)


def remove_file(key):
    if key:
        try:
            (Path(settings.video_dir) / Path(key).name).unlink(missing_ok=True)
        except OSError:
            logger.warning("Unable to remove video file")


@router.delete("/lessons/{lesson_id}", status_code=204)
def delete_lesson(lesson_id: int, db: SessionDep, user: AdminUser):
    lesson = lookup(db, lesson_id, user)
    key = lesson.video_key
    db.delete(lesson)
    db.commit()
    remove_file(key)


@router.put("/lessons/{lesson_id}/video")
async def upload_video(lesson_id: int, request: Request, db: SessionDep, user: AdminUser):
    lesson = lookup(db, lesson_id, user)  # Authorization and existence before reading the body.
    directory = Path(settings.video_dir)
    directory.mkdir(parents=True, exist_ok=True)
    temporary = directory / (uuid4().hex + ".tmp")
    final = None
    size = 0
    prefix = bytearray()
    try:
        with temporary.open("xb") as output:
            async for chunk in request.stream():
                size += len(chunk)
                if size > settings.max_video_mb * 1024 * 1024:
                    raise ServiceError("VIDEO_TOO_LARGE", "Video exceeds size limit")
                if len(prefix) < 12:
                    prefix.extend(chunk[:12 - len(prefix)])
                output.write(chunk)
        if len(prefix) >= 8 and prefix[4:8] == b"ftyp":
            kind = "mp4"
        elif prefix[:4] == bytes.fromhex("1a45dfa3"):
            kind = "webm"
        else:
            raise ServiceError("UNSUPPORTED_VIDEO_TYPE", "Unsupported video type")
        final = directory / f"{uuid4()}.{kind}"
        temporary.rename(final)
        old_key = lesson.video_key
        lesson.video_key, lesson.video_type, lesson.video_size = final.name, kind, size
        if settings.video_persist_postgres:
            replace_backup(db, lesson.id, final)
        else:
            db.execute(delete(VideoChunk).where(VideoChunk.lesson_id == lesson.id))
        db.commit()
    except BaseException:
        db.rollback()
        temporary.unlink(missing_ok=True)
        if final:
            final.unlink(missing_ok=True)
        raise
    remove_file(old_key)
    return present(lesson, admin=True)


@router.get("/lessons/{lesson_id}/video")
def video(lesson_id: int, request: Request, db: SessionDep, user: CurrentUser):
    lesson = lookup(db, lesson_id, user)
    if not allowed(db, user, lesson):
        raise HTTPException(403, "Not allowed")
    if not lesson.video_key:
        raise ServiceError("VIDEO_NOT_FOUND", "Video not found")
    path = Path(settings.video_dir) / Path(lesson.video_key).name
    if not path.is_file():
        logger.warning("Video file missing for lesson %s", lesson.id)
        raise ServiceError("VIDEO_NOT_FOUND", "Video not found")
    range_header = request.headers.get("range")
    if range_header:
        match = re.fullmatch(r"bytes=(\d{0,20})-(\d{0,20})", range_header)
        valid = bool(match and (match.group(1) or match.group(2)))
        if valid:
            start, end = match.groups()
            size = path.stat().st_size
            valid = (not start and int(end) > 0) or (bool(start) and int(start) < size and (not end or int(end) >= int(start)))
        if not valid:
            return problem(request, 416, "Range Not Satisfiable", "Invalid byte range",
                           headers={"Content-Range": f"bytes */{path.stat().st_size}"})
    return FileResponse(path, media_type=f"video/{lesson.video_type}",
                        headers={"Cache-Control": "private", "X-Content-Type-Options": "nosniff"})


@router.put("/lessons/{lesson_id}/progress")
def set_progress(lesson_id: int, data: ProgressInput, db: SessionDep, user: CurrentUser):
    lesson = lookup(db, lesson_id, user)
    if user.role != "student" or not enrolled(db, user, lesson.course_id):
        raise HTTPException(403, "Enrollment required")
    if data.completed:
        db.execute(insert(LessonProgress).values(student_id=user.student_id, lesson_id=lesson_id).on_conflict_do_nothing())
    else:
        db.execute(delete(LessonProgress).where(LessonProgress.student_id == user.student_id, LessonProgress.lesson_id == lesson_id))
    db.commit()
    return {"completed": data.completed}


@router.get("/courses/{course_id}/progress")
def course_progress(course_id: str, db: SessionDep, user: CurrentUser):
    if db.get(Course, course_id) is None:
        raise ServiceError("COURSE_NOT_FOUND", "Course not found")
    if not enrolled(db, user, course_id):
        return {"completedLessonIds": [], "completedLessons": 0, "totalLessons": 0, "percent": 0, "nextLessonId": None}
    lessons = db.scalars(select(Lesson).where(Lesson.course_id == course_id, Lesson.video_key.is_not(None)).order_by(Lesson.position, Lesson.id)).all()
    done = set(db.scalars(select(LessonProgress.lesson_id).where(LessonProgress.student_id == user.student_id,
               LessonProgress.lesson_id.in_([item.id for item in lessons]))).all())
    ids = [item.id for item in lessons if item.id in done]
    total = len(lessons)
    return {"completedLessonIds": ids, "completedLessons": len(ids), "totalLessons": total,
            "percent": len(ids) * 100 // total if total else 0,
            "nextLessonId": next((item.id for item in lessons if item.id not in done), None)}
