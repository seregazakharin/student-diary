from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Id = Annotated[int, Field(gt=0, le=2**63 - 1)]
Text = Annotated[str, StringConstraints(strip_whitespace=True)]
Name = Annotated[Text, Field(min_length=1, max_length=100)]
Year = Annotated[int, Field(ge=1, le=6)]
NAME_PATTERN = r"^[А-ЯЁ][а-яё]+(-[А-ЯЁ][а-яё]+)*$"


class Input(BaseModel):
    model_config = ConfigDict(
        extra="forbid", from_attributes=True, strict=True
    )


class Person(Input):
    first_name: Text = Field(pattern=NAME_PATTERN, max_length=50)
    last_name: Text = Field(pattern=NAME_PATTERN, max_length=50)


class Login(Input):
    login: Text = Field(pattern=r"^[a-zA-Z0-9_.-]{3,40}$")
    password: str = Field(min_length=8, max_length=128)


class Register(Person, Login):
    pass


class UserOut(Person):
    id: Id
    login: str
    is_teacher: bool


class PasswordChange(Input):
    old_password: str = Field(min_length=8, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class Refresh(Input):
    refresh_token: str = Field(min_length=1, max_length=128)


class Tokens(Refresh):
    access_token: str
    token_type: str = "bearer"


class FacultyIn(Input):
    name: Name


class FacultyOut(FacultyIn):
    id: Id


class GroupIn(Input):
    faculty_id: Id
    number: Name
    year: Year


class GroupOut(GroupIn):
    id: Id


class StudentIn(Person):
    group_id: Id
    user_id: Id | None = None


class StudentOut(StudentIn):
    id: Id


class SubjectIn(Input):
    name: Name
    passing_score: int = Field(ge=1, le=100)
    total_lessons: int = Field(ge=1, le=1000)


class SubjectOut(SubjectIn):
    id: Id


class GradeIn(Input):
    score: int = Field(ge=0, le=100)
    lessons_left: int = Field(ge=0, le=1000)


class GradeOut(GradeIn):
    student_id: Id
    subject_id: Id
