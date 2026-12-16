from sqlalchemy import CheckConstraint, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    first_name: Mapped[str]
    last_name: Mapped[str]
    login: Mapped[str] = mapped_column(unique=True)
    password_hash: Mapped[str]
    is_teacher: Mapped[bool] = mapped_column(default=False)


class LoginSession(Base):
    __tablename__ = "sessions"

    access_hash: Mapped[str] = mapped_column(primary_key=True)
    refresh_hash: Mapped[str] = mapped_column(unique=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    access_until: Mapped[int]
    refresh_until: Mapped[int]


class Faculty(Base):
    __tablename__ = "faculties"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(unique=True)


class Group(Base):
    __tablename__ = "groups"
    __table_args__ = (
        UniqueConstraint("faculty_id", "number"),
        CheckConstraint("year BETWEEN 1 AND 6"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    number: Mapped[str]
    faculty_id: Mapped[int] = mapped_column(ForeignKey("faculties.id"))
    year: Mapped[int]


class Student(Base):
    __tablename__ = "students"

    id: Mapped[int] = mapped_column(primary_key=True)
    first_name: Mapped[str]
    last_name: Mapped[str]
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.id"))
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), unique=True
    )


class Subject(Base):
    __tablename__ = "subjects"
    __table_args__ = (
        CheckConstraint("passing_score BETWEEN 1 AND 100"),
        CheckConstraint("total_lessons > 0"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(unique=True)
    passing_score: Mapped[int]
    total_lessons: Mapped[int]


class Grade(Base):
    __tablename__ = "grades"
    __table_args__ = (
        UniqueConstraint("student_id", "subject_id"),
        CheckConstraint("score BETWEEN 0 AND 100"),
        CheckConstraint("lessons_left >= 0"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE")
    )
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id"))
    score: Mapped[int]
    lessons_left: Mapped[int]
