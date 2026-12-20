"""Public tag lookup and admin assignment."""
from fastapi import APIRouter
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from auth import AdminUser, SessionDep
from models import Course, CourseTag, Tag
from services import ServiceError

router = APIRouter(tags=["course tags"])


class TagInput(BaseModel):
    name: str = Field(min_length=1, max_length=40, pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")


class TagAssignment(BaseModel):
    tags: list[str] = Field(max_length=20)


@router.get("/tags")
def list_tags(db: SessionDep):
    rows = db.execute(select(Tag.name, func.count(CourseTag.course_id)).outerjoin(CourseTag).group_by(Tag.id).order_by(func.count(CourseTag.course_id).desc(), Tag.name)).all()
    return [{"name": name, "courses": count} for name, count in rows]


@router.post("/tags", status_code=201)
def create_tag(data: TagInput, db: SessionDep, user: AdminUser):
    db.execute(insert(Tag).values(name=data.name).on_conflict_do_nothing(index_elements=[Tag.name]))
    db.commit()
    return {"name": data.name}


@router.delete("/tags/{name}", status_code=204)
def delete_tag(name: str, db: SessionDep, user: AdminUser):
    tag = db.scalar(select(Tag).where(Tag.name == name))
    if tag is None:
        raise ServiceError("TAG_NOT_FOUND", "Tag not found")
    db.delete(tag)
    db.commit()


@router.put("/courses/{course_id}/tags")
def set_course_tags(course_id: str, data: TagAssignment, db: SessionDep, user: AdminUser):
    if db.get(Course, course_id) is None:
        raise ServiceError("COURSE_NOT_FOUND", "Course not found")
    names = sorted(set(data.tags))
    tags = db.scalars(select(Tag).where(Tag.name.in_(names))).all()
    if len(tags) != len(names):
        raise ServiceError("TAG_NOT_FOUND", "One or more tags do not exist")
    db.execute(delete(CourseTag).where(CourseTag.course_id == course_id))
    db.add_all(CourseTag(course_id=course_id, tag_id=tag.id) for tag in tags)
    db.commit()
    return {"tags": names}
