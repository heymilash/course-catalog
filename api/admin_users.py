"""Administrator-only account management."""
from fastapi import APIRouter, HTTPException, Query, Response
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, or_, select
from email_validator import EmailNotValidError, validate_email

from auth import AdminUser, SessionDep
from models import Student, User
from services import commit

router = APIRouter(prefix="/admin/users", tags=["admin users"])


class AccountEdit(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: str = Field(max_length=320)

    @field_validator("name")
    @classmethod
    def valid_name(cls, value):
        value = value.strip()
        if len(value) < 2:
            raise ValueError("Name must have at least 2 characters")
        return value

    @field_validator("email")
    @classmethod
    def valid_email(cls, value):
        try:
            return validate_email(value, check_deliverability=False, test_environment=True).normalized.lower()
        except EmailNotValidError as exc:
            raise ValueError("Invalid email address") from exc


@router.get("")
def list_users(db: SessionDep, admin: AdminUser, page: int = Query(1, ge=1), page_size: int = Query(25, ge=1, le=100), q: str = Query("", max_length=320)):
    query = q.strip()
    condition = or_(User.email.icontains(query, autoescape=True), Student.name.icontains(query, autoescape=True)) if query else True
    total = db.scalar(select(func.count(User.id)).outerjoin(Student, User.student_id == Student.id).where(condition))
    rows = db.execute(select(User, Student.name).outerjoin(Student, User.student_id == Student.id)
                      .where(condition).order_by(User.id).offset((page - 1) * page_size).limit(page_size)).all()
    return {"total": total, "page": page, "users": [
        {"id": user.id, "email": user.email, "role": user.role, "name": name, "studentId": user.student_id}
        for user, name in rows
    ]}


@router.put("/{user_id}")
def edit_student(user_id: int, data: AccountEdit, db: SessionDep, admin: AdminUser):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(404, "Account not found")
    if user.role != "student" or user.student_id is None:
        raise HTTPException(403, "Only student accounts can be edited here")
    student = db.get(Student, user.student_id)
    if student is None:
        raise HTTPException(409, "Student profile not found")
    user.email = student.email = data.email
    student.name = data.name
    commit(db)
    return {"id": user.id, "email": user.email, "name": student.name, "role": user.role}


@router.delete("/{user_id}", status_code=204)
def delete_student(user_id: int, db: SessionDep, admin: AdminUser):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(404, "Account not found")
    if user.role != "student" or user.student_id is None or user.id == admin.id:
        raise HTTPException(403, "Only student accounts can be deleted")
    student = db.get(Student, user.student_id)
    db.delete(user)
    db.flush()
    if student is not None:
        db.delete(student)
    commit(db)
    return Response(status_code=204)
