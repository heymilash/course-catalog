"""AI provider boundary and deterministic mock embeddings."""
import hashlib
import json
import logging
import math
from pathlib import Path
import re
import time

from sqlalchemy import select
from config import settings
from models import Course, CourseEmbedding
from services import ServiceError

logger = logging.getLogger(__name__)


def model_name():
    return "mock-hashed-bow" if settings.ai_mode == "mock" else settings.openai_embedding_model


def vector(text):
    if settings.ai_mode == "mock":
        result = [0.0] * settings.embedding_dimensions
        for word in re.findall(r"\w+", text.lower()):
            index = int.from_bytes(hashlib.sha256(word.encode()).digest()[:8], "big") % len(result)
            result[index] += 1.0
        return result
    if not settings.openai_api_key or not settings.openai_embedding_model:
        raise ServiceError("AI_UNAVAILABLE", "AI service unavailable")
    try:
        from openai import OpenAI
        client = OpenAI(api_key=settings.openai_api_key, timeout=20, max_retries=1)
        response = client.embeddings.create(model=settings.openai_embedding_model, input=text,
                                            dimensions=settings.embedding_dimensions)
        return response.data[0].embedding
    except Exception as exc:
        logger.warning("Embedding request failed (%s)", type(exc).__name__)
        raise ServiceError("AI_UNAVAILABLE", "AI service unavailable") from None


def update_embedding(db, course):
    content = f"{course.title}\n{course.description}\n{course.level}"
    digest = hashlib.sha256(content.encode()).hexdigest()
    row = db.get(CourseEmbedding, course.id)
    if row and row.content_hash == digest and row.model == model_name():
        return
    values = vector(content)
    if row is None:
        row = CourseEmbedding(course_id=course.id, model=model_name(), content_hash=digest, embedding=values)
        db.add(row)
    else:
        row.model, row.content_hash, row.embedding = model_name(), digest, values
    db.commit()


def cosine(left, right):
    if len(left) != len(right):
        return 0.0
    norm = math.sqrt(sum(x*x for x in left) * sum(x*x for x in right))
    return sum(a*b for a, b in zip(left, right)) / norm if norm else 0.0


def search(db, query, limit):
    needle = vector(query)
    rows = db.execute(select(Course, CourseEmbedding).join(CourseEmbedding)).all()
    results = []
    for course, embedding in rows:
        if embedding.model != model_name():
            continue
        score = cosine(needle, embedding.embedding)
        if score >= settings.search_min_score:
            results.append({"courseId": course.id, "title": course.title, "score": score})
    return sorted(results, key=lambda row: (-row["score"], row["courseId"]))[:limit]


def chat(user_text, courses, instruction):
    if not settings.openai_api_key or not settings.openai_model:
        raise ServiceError("AI_UNAVAILABLE", "AI service unavailable")
    try:
        from openai import OpenAI
        client = OpenAI(api_key=settings.openai_api_key, timeout=20, max_retries=0)
        prompt = Path(__file__).with_name("prompts").joinpath("advisor.md").read_text(encoding="utf-8")
        start = time.monotonic()
        response = client.responses.create(model=settings.openai_model, instructions=prompt + "\n" + instruction,
            input=[{"role": "user", "content": json.dumps({"request": user_text, "courses": courses}, ensure_ascii=False)}],
            max_output_tokens=500)
        logger.info("AI model=%s duration_ms=%d tokens=%s", settings.openai_model,
                    int((time.monotonic() - start) * 1000), getattr(response.usage, "total_tokens", None))
        return response.output_text
    except Exception as exc:
        logger.warning("AI request failed (%s)", type(exc).__name__)
        raise ServiceError("AI_UNAVAILABLE", "AI service unavailable") from None
