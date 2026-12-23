from typing import Annotated

from fastapi import Cookie, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import User, UserSession, utcnow
from app.security import COOKIE_NAME, hash_secret

Db = Annotated[Session, Depends(get_db)]


def current_user(db: Db, token: Annotated[str | None, Cookie(alias=COOKIE_NAME)] = None) -> User:
    user = None
    if token:
        user = db.scalar(
            select(User)
            .join(UserSession, UserSession.user_id == User.id)
            .where(UserSession.token_hash == hash_secret(token), UserSession.expires_at > utcnow())
        )
    if user is None:
        raise HTTPException(401, "Entre na sua conta para continuar.")
    return user


CurrentUser = Annotated[User, Depends(current_user)]
