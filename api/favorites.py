"""Personal course favorites, scoped to the authenticated student."""
from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from auth import CurrentUser, SessionDep
from models import Course, Favorite
from schemas import CourseOut
from services import ServiceError

router = APIRouter(tags=["favorites"])


def student_id(user):
    if user.role != "student" or not user.student_id:
        raise HTTPException(403, "Student account required")
    return user.student_id


@router.get("/favorites", response_model=list[CourseOut])
def list_favorites(db: SessionDep, user: CurrentUser):
    return db.scalars(select(Course).join(Favorite).where(Favorite.student_id == student_id(user)).order_by(Course.title)).all()


@router.put("/favorites/{course_id}", status_code=204)
def add_favorite(course_id: str, db: SessionDep, user: CurrentUser):
    id = student_id(user)
    if db.get(Course, course_id) is None:
        raise ServiceError("COURSE_NOT_FOUND", "Course not found")
    db.execute(insert(Favorite).values(student_id=id, course_id=course_id).on_conflict_do_nothing())
    db.commit()


@router.delete("/favorites/{course_id}", status_code=204)
def remove_favorite(course_id: str, db: SessionDep, user: CurrentUser):
    favorite = db.get(Favorite, (student_id(user), course_id))
    if favorite:
        db.delete(favorite)
        db.commit()
