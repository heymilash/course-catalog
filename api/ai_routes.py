"""Authenticated AI features with a shared per-user request budget."""
import json
import re
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import select

from auth import CurrentUser, SessionDep
from config import settings
from models import Course, Enrollment
from services import ServiceError, SlidingWindowLimiter
import ai_service

router = APIRouter(tags=["assistant"])
_limiter = SlidingWindowLimiter(10, 60)


class Interests(BaseModel):
    interests: str = Field(min_length=3, max_length=500)


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=500)


class Recommendation(BaseModel):
    courseId: str
    reason: str = Field(max_length=300)


class Recommendations(BaseModel):
    recommendations: list[Recommendation] = Field(min_length=1, max_length=5)


def limit_user(user):
    retry = _limiter.reserve(user.id)
    if retry is not None:
        raise HTTPException(429, "Too many AI requests", headers={"Retry-After": str(retry)})


@router.get("/search")
def semantic_search(q: Annotated[str, Query(min_length=2, max_length=200)],
                    limit: Annotated[int, Query(ge=1, le=10)] = 5, *, db: SessionDep, user: CurrentUser):
    limit_user(user)
    return ai_service.search(db, q, limit)


@router.post("/ai/recommend")
def recommend(data: Interests, db: SessionDep, user: CurrentUser):
    limit_user(user)
    courses = db.scalars(select(Course).order_by(Course.id)).all()
    enrolled = set(db.scalars(select(Enrollment.course_id).where(Enrollment.student_id == user.student_id)).all()) if user.student_id else set()
    candidates = [c for c in courses if c.id not in enrolled]
    if not candidates:
        raise ServiceError("AI_BAD_RESPONSE", "No eligible courses")
    public = [{"id": c.id, "title": c.title, "description": c.description, "credits": c.credits, "level": c.level} for c in candidates]
    if settings.ai_mode == "mock":
        ranked = ai_service.search(db, data.interests, 10)
        scores = {row["courseId"]: row["score"] for row in ranked}
        chosen = sorted(candidates, key=lambda c: (-scores.get(c.id, 0), c.id))[:5]
        result = Recommendations(recommendations=[Recommendation(courseId=c.id, reason="Relevant course in the catalog.") for c in chosen])
    else:
        allowed = {c.id for c in candidates}
        for _ in range(2):
            raw = ai_service.chat(data.interests, public, 'Return JSON {"recommendations":[{"courseId":"...","reason":"..."}]} with 1 to 5 distinct courses.')
            try:
                result = Recommendations.model_validate(json.loads(raw))
                ids = [item.courseId for item in result.recommendations]
                if len(ids) == len(set(ids)) and set(ids) <= allowed:
                    break
            except (ValueError, ValidationError):
                pass
        else:
            raise ServiceError("AI_BAD_RESPONSE", "Invalid recommendations")
    return {**result.model_dump(), "mode": settings.ai_mode, "model": "mock" if settings.ai_mode == "mock" else settings.openai_model}


@router.post("/ai/ask")
def ask(data: Question, db: SessionDep, user: CurrentUser):
    limit_user(user)
    sources = ai_service.search(db, data.question, 4)
    if not sources:
        return {"answer": "There are no suitable courses in the catalog", "sources": []}
    if settings.ai_mode == "mock":
        answer = "Relevant courses: " + ", ".join(row["title"] for row in sources)
    else:
        ids = [row["courseId"] for row in sources]
        courses = db.scalars(select(Course).where(Course.id.in_(ids))).all()
        public = [{"id": c.id, "title": c.title, "description": c.description, "credits": c.credits, "level": c.level} for c in courses]
        answer = ai_service.chat(data.question, public, "Answer only from the supplied courses, as plain text; do not mention other courses or identifiers.")
        # Drop references to known catalog courses that were not retrieved.
        others = db.scalars(select(Course).where(Course.id.not_in(ids))).all()
        for other in others:
            for value in (other.id, other.title):
                answer = re.sub(re.escape(value), "[course unavailable]", answer, flags=re.IGNORECASE)
    return {"answer": answer, "sources": sources}
