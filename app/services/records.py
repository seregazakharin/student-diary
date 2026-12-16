from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from app.core import cache


async def get_or_404(db, model, record_id):
    record = await db.get(model, record_id)
    if record is None:
        raise HTTPException(404, "Запись не найдена")
    return record


async def get_page(db, query, request, offset, limit):
    # В адрес запроса входят фильтры и параметры пагинации
    key = str(request.url)
    data = await cache.get(key)
    if data is None:
        rows = await db.scalars(query.offset(offset).limit(limit))
        data = rows.all()
        await cache.save(key, data)
    return data


async def commit(db):
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(409, "Дубликат или нарушение связи между записями")
    await cache.clear()


async def save(db, record):
    db.add(record)
    await commit(db)
    return record


async def delete_record(db, model, record_id):
    record = await get_or_404(db, model, record_id)
    await db.delete(record)
    await commit(db)
