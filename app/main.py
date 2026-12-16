from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import analytics, auth, diary
from app.core import cache
from app.db import database


@asynccontextmanager
async def lifespan(app):
    yield
    await cache.redis.aclose()
    await database.engine.dispose()


app = FastAPI(title="Электронный дневник", lifespan=lifespan)
app.include_router(auth.router)
app.include_router(diary.router, tags=["Дневник"])
app.include_router(analytics.router)
