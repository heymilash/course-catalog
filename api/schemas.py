#describe data models for the course catalog API
from datetime import datetime
from typing import Literal

from email_validator import EmailNotValidError, validate_email
from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic.alias_generators import to_camel


class Token(BaseModel):
    """OAuth2 response names remain snake_case (RFC 6749)."""
    access_token: str
    token_type: str = "bearer"


class CamelModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        validate_by_name=True,
        validate_by_alias=True,
        from_attributes=True,
    )


class UserOut(CamelModel):
    id: int
    email: str
    role: str
    student_id: int | None


class RegistrationIn(CamelModel):
    email: str
    name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        try:
            return validate_email(value, check_deliverability=False, test_environment=True).normalized.lower()
        except EmailNotValidError as exc:
            raise ValueError("Invalid email address") from exc

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise ValueError("Name must have at least 2 characters")
        return value


class CourseOut(CamelModel):
    id: str
    title: str
    description: str
    credits: int
    is_elective: bool
    likes: int
    level: str
    tags: list[str] = []
    lessons_count: int = 0
    duration_seconds: int = 0
    enrolled_count: int = 0


class CourseIn(CamelModel):
    model_config = ConfigDict(alias_generator=to_camel, validate_by_name=True,
                              validate_by_alias=True, extra="forbid")
    id: str = Field(min_length=1, max_length=64, pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")
    title: str = Field(min_length=3, max_length=120)
    description: str = Field(max_length=2000)
    credits: int = Field(gt=0)
    is_elective: bool = False
    level: Literal["beginner", "intermediate", "advanced"]


class CourseUpdate(CamelModel):
    model_config = ConfigDict(alias_generator=to_camel, validate_by_name=True,
                              validate_by_alias=True, extra="forbid")
    title: str = Field(min_length=3, max_length=120)
    description: str = Field(max_length=2000)
    credits: int = Field(gt=0)
    is_elective: bool = False
    level: Literal["beginner", "intermediate", "advanced"]


class StudentIn(CamelModel):
    name: str = Field(min_length=2)
    email: str

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return RegistrationIn.normalize_email(value)


class StudentOut(StudentIn):
    id: int


class EnrollmentIn(CamelModel):
    course_id: str
    student_id: int


class EnrollmentOut(CamelModel):
    id: int
    course_id: str
    student_id: int
    enrolled_at: datetime


class EnrollmentDetail(EnrollmentOut):
    course_title: str
    student_name: str


class CourseStats(CamelModel):
    course_id: str
    enrolled: int
