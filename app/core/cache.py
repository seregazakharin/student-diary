import json

from fastapi.encoders import jsonable_encoder
from redis.asyncio import Redis

from app.core.config import REDIS_URL

redis = Redis.from_url(REDIS_URL, decode_responses=True)


async def get(key):
    value = await redis.get(f"diary:{key}")
    if value is not None:
        return json.loads(value)


async def save(key, data):
    value = json.dumps(jsonable_encoder(data))
    await redis.set(f"diary:{key}", value, ex=60)


async def clear():
    # После изменения данных удаляем только кеш дневника
    async for key in redis.scan_iter(match="diary:*"):
        await redis.delete(key)
