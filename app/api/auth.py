from time import time

from fastapi import APIRouter, HTTPException
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from starlette.concurrency import run_in_threadpool

from app.core.security import (
    CurrentUser,
    check_password,
    digest,
    hasher,
    new_session,
)
from app.db.database import DB
from app.models.diary import LoginSession, User
from app.schemas.diary import (
    Login,
    PasswordChange,
    Refresh,
    Register,
    Tokens,
    UserOut,
)

router = APIRouter(prefix="/auth", tags=["Авторизация"])


@router.post("/register", response_model=UserOut, status_code=201)
async def register(data: Register, db: DB):
    user = User(
        **data.model_dump(exclude={"password"}),
        password_hash=await run_in_threadpool(hasher.hash, data.password),
    )
    db.add(user)
    try:
        await db.flush()
        # В локальном дневнике преподаватель регистрируется первым
        user.is_teacher = user.id == 1
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(409, "Этот логин уже занят")
    return user


@router.post("/login")
async def login(data: Login, db: DB) -> Tokens:
    user = await db.scalar(select(User).where(User.login == data.login))
    if not await check_password(user, data.password):
        raise HTTPException(401, "Неверный логин или пароль")
    await db.execute(
        delete(LoginSession).where(LoginSession.refresh_until <= int(time()))
    )
    tokens = new_session(db, user.id)
    await db.commit()
    return tokens


@router.post("/refresh")
async def refresh(data: Refresh, db: DB) -> Tokens:
    # Старый refresh-токен можно обменять только один раз
    user_id = await db.scalar(
        delete(LoginSession)
        .where(
            LoginSession.refresh_hash == digest(data.refresh_token),
            LoginSession.refresh_until > int(time()),
        )
        .returning(LoginSession.user_id)
    )
    if user_id is None:
        raise HTTPException(401, "Недействительный refresh-токен")
    tokens = new_session(db, user_id)
    await db.commit()
    return tokens


@router.put("/password", status_code=204)
async def change_password(data: PasswordChange, db: DB, user: CurrentUser):
    if not await check_password(user, data.old_password):
        raise HTTPException(401, "Неверный старый пароль")
    if data.old_password == data.new_password:
        raise HTTPException(422, "Пароли должны различаться")
    user.password_hash = await run_in_threadpool(
        hasher.hash, data.new_password
    )
    await db.execute(
        delete(LoginSession).where(LoginSession.user_id == user.id)
    )
    await db.commit()
