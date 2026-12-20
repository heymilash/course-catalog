"""Translate REST errors into RFC 9457 Problem Details."""
from http import HTTPStatus
import logging
from datetime import datetime, timezone

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from sqlalchemy.exc import SQLAlchemyError

from services import ServiceError

BASE = "https://example.com/problems/"
logger = logging.getLogger(__name__)
PROBLEMS = {
    "EMAIL_TAKEN": (409, "email-taken", "Email already in use"),
    "ALREADY_ENROLLED": (409, "already-enrolled", "Already enrolled"),
    "COURSE_NOT_FOUND": (404, "course-not-found", "Course not found"),
    "COURSE_ID_TAKEN": (409, "course-id-taken", "Course ID already exists"),
    "COURSE_HAS_ENROLLMENTS": (409, "course-has-enrollments", "Course has enrollments"),
    "STUDENT_NOT_FOUND": (404, "student-not-found", "Student not found"),
    "ENROLLMENT_NOT_FOUND": (404, "enrollment-not-found", "Enrollment not found"),
    "LESSON_NOT_FOUND": (404, "lesson-not-found", "Lesson not found"),
    "VIDEO_NOT_FOUND": (404, "video-not-found", "Video not found"),
    "VIDEO_TOO_LARGE": (413, "video-too-large", "Video too large"),
    "UNSUPPORTED_VIDEO_TYPE": (415, "unsupported-video-type", "Unsupported video type"),
    "AI_UNAVAILABLE": (503, "ai-unavailable", "AI service unavailable"),
    "AI_BAD_RESPONSE": (502, "ai-bad-response", "Invalid AI response"),
    "TAG_NOT_FOUND": (404, "tag-not-found", "Tag not found"),
    "INVALID_NAME": (422, "invalid-name", "Invalid name"),
}


def problem(
    request: Request,
    status: int,
    title: str,
    detail: str | None = None,
    type: str = "about:blank",
    headers: dict | None = None,
    **extra,
) -> JSONResponse:
    body = {"type": type, "title": title, "status": status}
    if detail is not None:
        body["detail"] = detail
    body["instance"] = request.url.path
    body.update(extra)
    return JSONResponse(body, status_code=status, headers=headers,
                        media_type="application/problem+json")


def install(app: FastAPI) -> None:
    @app.exception_handler(SQLAlchemyError)
    async def on_database_error(request: Request, exc: SQLAlchemyError):
        logger.error("Database operation failed (%s)", type(exc).__name__)
        return problem(request, 503, "Service Unavailable", "Database unavailable")

    @app.exception_handler(Exception)
    async def on_unexpected_error(request: Request, exc: Exception):
        logger.error("Unexpected request failure (%s)", type(exc).__name__)
        return problem(request, 500, "Internal Server Error", "An unexpected error occurred")

    @app.exception_handler(RequestValidationError)
    async def on_validation_error(request: Request, exc: RequestValidationError):
        errors = [
            {"field": ".".join(str(part) for part in error["loc"][1:]),
             "message": error["msg"]}
            for error in exc.errors()
        ]
        return problem(request, 422, "Validation failed",
                       f"{len(errors)} invalid value(s) in the request",
                       type=BASE + "validation-error", errors=errors)

    @app.exception_handler(ServiceError)
    async def on_service_error(request: Request, exc: ServiceError):
        status, slug, title = PROBLEMS[exc.code]
        return problem(request, status, title, exc.message, type=BASE + slug)

    @app.exception_handler(StarletteHTTPException)
    async def on_http_error(request: Request, exc: StarletteHTTPException):
        if exc.status_code in (401, 403, 429):
            logger.warning("%s access refused status=%s user_id=%s method=%s",
                           datetime.now(timezone.utc).isoformat(), exc.status_code,
                           getattr(request.state, "audit_user_id", "anonymous"), request.method)
        title = HTTPStatus(exc.status_code).phrase
        detail = str(exc.detail) if exc.detail != title else None
        type_url = BASE + "rate-limited" if exc.status_code == 429 else "about:blank"
        return problem(request, exc.status_code, title, detail, type=type_url,
                       headers=exc.headers)
