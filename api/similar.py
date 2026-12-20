"""Public similar courses from stored vectors, without a provider call."""
from typing import Annotated
from fastapi import APIRouter, Query
from sqlalchemy import select
from auth import SessionDep
from models import Course, CourseEmbedding
from services import ServiceError
from ai_service import cosine

router = APIRouter(tags=["similar courses"])


@router.get("/courses/{course_id}/similar")
def similar_courses(course_id: str, db: SessionDep, limit: Annotated[int, Query(ge=1, le=10)] = 4):
    if db.get(Course, course_id) is None:
        raise ServiceError("COURSE_NOT_FOUND", "Course not found")
    source = db.get(CourseEmbedding, course_id)
    if source is None:
        return []
    rows = db.execute(select(Course, CourseEmbedding).join(CourseEmbedding).where(Course.id != course_id, CourseEmbedding.model == source.model)).all()
    results = [{"courseId": course.id, "title": course.title, "score": cosine(source.embedding, embedding.embedding)} for course, embedding in rows]
    return sorted(results, key=lambda row: (-row["score"], row["courseId"]))[:limit]
