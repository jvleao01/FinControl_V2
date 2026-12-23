from typing import Annotated, Literal

from fastapi import Cookie, Depends, HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Partnership, User, UserSession, utcnow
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


def active_partnership(db: Session, user_id: int) -> Partnership | None:
    return db.scalar(
        select(Partnership).where(
            Partnership.ended_at.is_(None),
            or_(Partnership.user_a_id == user_id, Partnership.user_b_id == user_id),
        )
    )


def active_partner(db: Session, user: User) -> User | None:
    link = active_partnership(db, user.id)
    if link is None:
        return None
    return db.get(User, link.user_b_id if link.user_a_id == user.id else link.user_a_id)


def view_owner(user: CurrentUser, db: Db, view: Literal["me", "partner"] = "me") -> User:
    """Dono dos dados exibidos. Usar somente em rotas de leitura."""
    if view == "me":
        return user
    partner = active_partner(db, user)
    if partner is None:
        raise HTTPException(403, "Você não tem um parceiro vinculado.")
    return partner


ViewOwner = Annotated[User, Depends(view_owner)]


def can_view(db: Session, user: User, owner_id: int) -> bool:
    if owner_id == user.id:
        return True
    partner = active_partner(db, user)
    return partner is not None and partner.id == owner_id
