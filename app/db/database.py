from typing import Annotated

from fastapi import Depends
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import DB_PATH


class Base(DeclarativeBase):
    pass


def make_engine(path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{path}")

    @event.listens_for(engine.sync_engine, "connect")
    def enable_foreign_keys(connection, _):
        # В SQLite внешние ключи включаются для каждого подключения
        connection.execute("PRAGMA foreign_keys=ON")

    return engine


engine = make_engine(DB_PATH)


async def get_db():
    async with AsyncSession(engine, expire_on_commit=False) as db:
        yield db


DB = Annotated[AsyncSession, Depends(get_db)]
