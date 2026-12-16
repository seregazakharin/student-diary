from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Request
from sqlalchemy import select

from app.core.security import CurrentUser, Teacher
from app.db.database import DB
from app.models.diary import Faculty, Grade, Group, Student, Subject, User
from app.schemas.diary import (
    FacultyIn,
    FacultyOut,
    GradeIn,
    GradeOut,
    GroupIn,
    GroupOut,
    Id,
    Name,
    StudentIn,
    StudentOut,
    SubjectIn,
    SubjectOut,
    Year,
)
from app.services.records import delete_record, get_or_404, get_page, save

router = APIRouter()
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0, le=2**31 - 1)]


@router.post("/faculties", response_model=FacultyOut, status_code=201)
async def add_faculty(data: FacultyIn, db: DB, user: Teacher):
    return await save(db, Faculty(**data.model_dump()))


@router.get("/faculties", response_model=list[FacultyOut])
async def faculties(
    request: Request,
    db: DB,
    user: CurrentUser,
    faculty_id: Id | None = None,
    name: Name | None = None,
    offset: Offset = 0,
    limit: Limit = 20,
):
    query = select(Faculty).order_by(Faculty.id)
    if faculty_id:
        query = query.where(Faculty.id == faculty_id)
    if name:
        query = query.where(Faculty.name.contains(name, autoescape=True))
    return await get_page(db, query, request, offset, limit)


@router.put("/faculties/{faculty_id}", response_model=FacultyOut)
async def edit_faculty(faculty_id: Id, data: FacultyIn, db: DB, user: Teacher):
    faculty = await get_or_404(db, Faculty, faculty_id)
    faculty.name = data.name
    return await save(db, faculty)


@router.delete("/faculties/{faculty_id}", status_code=204)
async def delete_faculty(faculty_id: Id, db: DB, user: Teacher):
    await delete_record(db, Faculty, faculty_id)


@router.post("/groups", response_model=GroupOut, status_code=201)
async def add_group(data: GroupIn, db: DB, user: Teacher):
    await get_or_404(db, Faculty, data.faculty_id)
    return await save(db, Group(**data.model_dump()))


@router.get("/groups", response_model=list[GroupOut])
async def groups(
    request: Request,
    db: DB,
    user: CurrentUser,
    group_id: Id | None = None,
    faculty_id: Id | None = None,
    year: Year | None = None,
    number: Name | None = None,
    offset: Offset = 0,
    limit: Limit = 20,
):
    query = select(Group).order_by(Group.id)
    if group_id:
        query = query.where(Group.id == group_id)
    if faculty_id:
        query = query.where(Group.faculty_id == faculty_id)
    if year:
        query = query.where(Group.year == year)
    if number:
        query = query.where(Group.number == number)
    return await get_page(db, query, request, offset, limit)


@router.put("/groups/{group_id}", response_model=GroupOut)
async def edit_group(group_id: Id, data: GroupIn, db: DB, user: Teacher):
    await get_or_404(db, Faculty, data.faculty_id)
    group = await get_or_404(db, Group, group_id)
    group.number = data.number
    group.faculty_id = data.faculty_id
    group.year = data.year
    return await save(db, group)


@router.delete("/groups/{group_id}", status_code=204)
async def delete_group(group_id: Id, db: DB, user: Teacher):
    await delete_record(db, Group, group_id)


async def check_student(db, data):
    await get_or_404(db, Group, data.group_id)
    if data.user_id:
        account = await get_or_404(db, User, data.user_id)
        if account.is_teacher:
            raise HTTPException(422, "Нужен аккаунт студента")


@router.post("/students", response_model=StudentOut, status_code=201)
async def add_student(data: StudentIn, db: DB, user: Teacher):
    await check_student(db, data)
    return await save(db, Student(**data.model_dump()))


@router.get("/students", response_model=list[StudentOut])
async def students(
    request: Request,
    db: DB,
    user: Teacher,
    student_id: Id | None = None,
    faculty: Name | None = None,
    group_id: Id | None = None,
    year: Year | None = None,
    offset: Offset = 0,
    limit: Limit = 20,
):
    query = select(Student).join(Group).join(Faculty).order_by(Student.id)
    if student_id:
        query = query.where(Student.id == student_id)
    if faculty:
        query = query.where(Faculty.name == faculty)
    if group_id:
        query = query.where(Student.group_id == group_id)
    if year:
        query = query.where(Group.year == year)
    return await get_page(db, query, request, offset, limit)


@router.put("/students/{student_id}", response_model=StudentOut)
async def edit_student(student_id: Id, data: StudentIn, db: DB, user: Teacher):
    await check_student(db, data)
    student = await get_or_404(db, Student, student_id)
    student.first_name = data.first_name
    student.last_name = data.last_name
    student.group_id = data.group_id
    student.user_id = data.user_id
    return await save(db, student)


@router.delete("/students/{student_id}", status_code=204)
async def delete_student(student_id: Id, db: DB, user: Teacher):
    await delete_record(db, Student, student_id)


@router.post("/subjects", response_model=SubjectOut, status_code=201)
async def add_subject(data: SubjectIn, db: DB, user: Teacher):
    return await save(db, Subject(**data.model_dump()))


@router.get("/subjects", response_model=list[SubjectOut])
async def subjects(
    request: Request,
    db: DB,
    user: CurrentUser,
    name: Name | None = None,
    offset: Offset = 0,
    limit: Limit = 20,
):
    query = select(Subject).order_by(Subject.id)
    if name:
        query = query.where(Subject.name.contains(name, autoescape=True))
    return await get_page(db, query, request, offset, limit)


@router.put(
    "/students/{student_id}/grades/{subject_id}", response_model=GradeOut
)
async def set_grade(
    student_id: Id, subject_id: Id, data: GradeIn, db: DB, user: Teacher
):
    await get_or_404(db, Student, student_id)
    subject = await get_or_404(db, Subject, subject_id)
    if data.lessons_left > subject.total_lessons:
        raise HTTPException(422, "Остаток занятий больше общего количества")

    # На каждую пару студент и дисциплина приходится одна текущая оценка
    grade = await db.scalar(
        select(Grade).filter_by(student_id=student_id, subject_id=subject_id)
    )
    if grade is None:
        grade = Grade(student_id=student_id, subject_id=subject_id)
    grade.score = data.score
    grade.lessons_left = data.lessons_left
    return await save(db, grade)
