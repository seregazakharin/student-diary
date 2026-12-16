import hashlib
import secrets
from time import time
from typing import Annotated

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from starlette.concurrency import run_in_threadpool

from app.db.database import DB
from app.models.diary import LoginSession, User
from app.schemas.diary import Tokens

hasher = PasswordHasher()
Bearer = Annotated[
    HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))
]


async def check_password(user, password):
    if user:
        try:
            return await run_in_threadpool(
                hasher.verify, user.password_hash, password
            )
        except VerifyMismatchError:
            pass
    return False


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def new_session(db, user_id):
    # В базе остаются только хеши случайных токенов
    access = secrets.token_urlsafe(32)
    refresh = secrets.token_urlsafe(32)
    now = int(time())
    db.add(
        LoginSession(
            user_id=user_id,
            access_hash=digest(access),
            refresh_hash=digest(refresh),
            access_until=now + 30 * 60,
            refresh_until=now + 7 * 86400,
        )
    )
    return Tokens(access_token=access, refresh_token=refresh)


async def current_user(db: DB, token: Bearer):
    if token:
        user = await db.scalar(
            select(User)
            .join(LoginSession)
            .where(
                LoginSession.access_hash == digest(token.credentials),
                LoginSession.access_until > int(time()),
            )
        )
        if user:
            return user
    raise HTTPException(
        401, "Войдите в систему", headers={"WWW-Authenticate": "Bearer"}
    )


CurrentUser = Annotated[User, Depends(current_user)]


async def require_teacher(user: CurrentUser):
    if not user.is_teacher:
        raise HTTPException(403, "Требуются права преподавателя")
    return user


Teacher = Annotated[User, Depends(require_teacher)]
