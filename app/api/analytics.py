from fastapi import APIRouter, Request
from sqlalchemy import func, select

from app.core import cache
from app.core.security import CurrentUser, Teacher
from app.db.database import DB
from app.models.diary import Grade, Group, Student, Subject
from app.schemas.diary import Id, StudentOut, UserOut, Year
from app.services.progress import behind, forecast
from app.services.records import get_or_404

router = APIRouter(tags=["Успеваемость"])


@router.get("/me")
async def profile(db: DB, user: CurrentUser):
    key = f"profile:{user.id}"
    data = await cache.get(key)
    if data is not None:
        return data

    student = await db.scalar(
        select(Student).where(Student.user_id == user.id)
    )
    data = {
        "user": UserOut.model_validate(user),
        "student": None,
        "progress": None,
    }
    if student:
        data["student"] = StudentOut.model_validate(student)
        data["progress"] = await forecast(db, student.id)
    await cache.save(key, data)
    return data


@router.get("/students/{student_id}/forecast")
async def student_forecast(student_id: Id, db: DB, user: Teacher):
    await get_or_404(db, Student, student_id)
    return await forecast(db, student_id)


@router.get("/risks")
async def risks(faculty_id: Id, year: Year, db: DB, user: Teacher):
    key = f"risks:{faculty_id}:{year}"
    data = await cache.get(key)
    if data is not None:
        return data

    rows = await db.execute(
        select(Student, Grade, Subject)
        .select_from(Student)
        .join(Group)
        .join(Grade, Grade.student_id == Student.id)
        .join(Subject)
        .where(Group.faculty_id == faculty_id, Group.year == year)
        .order_by(Student.id, Subject.name)
    )
    result = {}
    for student, grade, subject in rows:
        if not behind(grade, subject):
            continue
        if student.id not in result:
            result[student.id] = {
                "student": StudentOut.model_validate(student),
                "at_risk": [],
            }
        result[student.id]["at_risk"].append(subject.name)
    data = list(result.values())
    await cache.save(key, data)
    return data


@router.get("/ranking")
async def ranking(
    request: Request,
    db: DB,
    user: Teacher,
    group_id: Id | None = None,
    year: Year | None = None,
    subject_id: Id | None = None,
    faculty_id: Id | None = None,
):
    key = str(request.url)
    data = await cache.get(key)
    if data is not None:
        return data

    average = func.avg(Grade.score)
    query = (
        select(Student, average, func.round(average, 2))
        .join(Group)
        .join(Grade, Grade.student_id == Student.id)
        .group_by(Student.id)
        .order_by(average.desc(), Student.id)
    )
    if group_id:
        query = query.where(Group.id == group_id)
    if year:
        query = query.where(Group.year == year)
    if subject_id:
        query = query.where(Grade.subject_id == subject_id)
    if faculty_id:
        query = query.where(Group.faculty_id == faculty_id)

    # Студенты с одинаковым средним баллом делят одно место
    result = []
    rank = 0
    previous = None
    for student, score, rounded_score in await db.execute(query):
        if score != previous:
            rank += 1
            previous = score
        result.append(
            {
                "student_id": student.id,
                "first_name": student.first_name,
                "last_name": student.last_name,
                "average": rounded_score,
                "rank": rank,
            }
        )
    await cache.save(key, result)
    return result
