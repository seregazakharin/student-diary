from math import ceil

from sqlalchemy import select

from app.core import cache
from app.models.diary import Grade, Subject


def behind(grade, subject):
    # Сравниваем без округления. На точной границе студент успевает
    completed = subject.total_lessons - grade.lessons_left
    return (
        grade.score * subject.total_lessons < subject.passing_score * completed
    )


def study_plan(grade, subject):
    points = max(0, subject.passing_score - grade.score)
    left = grade.lessons_left
    if not points:
        return "Проходной балл набран. Повторить материал перед зачётом."
    if not left:
        return f"Занятия закончились. Уточнить, как добрать {points} б."
    target = ceil(points / left)
    if behind(grade, subject):
        action = "Разобрать ошибки и решить дополнительные задания"
    else:
        action = "Продолжать занятия в обычном темпе"
    return f"{action}. На следующем занятии набрать {target} б."


def lesson_targets(grade, subject):
    """Сколько баллов нужно иметь к концу каждого оставшегося занятия"""
    gap = max(0, subject.passing_score - grade.score)
    left = grade.lessons_left
    return [
        grade.score + ceil(gap * step / left) for step in range(1, left + 1)
    ]


async def forecast(db, student_id):
    key = f"forecast:{student_id}"
    data = await cache.get(key)
    if data is not None:
        return data

    rows = await db.execute(
        select(Grade, Subject)
        .join(Subject)
        .where(Grade.student_id == student_id)
        .order_by(Subject.name)
    )
    risks = []
    subjects = []
    for grade, subject in rows:
        if behind(grade, subject):
            risks.append(subject.name)
        subjects.append(
            {
                "subject_id": subject.id,
                "subject": subject.name,
                "score": grade.score,
                "passing_score": subject.passing_score,
                "lessons_left": grade.lessons_left,
                "total_lessons": subject.total_lessons,
                "plan": study_plan(grade, subject),
                "targets": lesson_targets(grade, subject),
            }
        )
    data = {"student_id": student_id, "at_risk": risks, "subjects": subjects}
    await cache.save(key, data)
    return data
