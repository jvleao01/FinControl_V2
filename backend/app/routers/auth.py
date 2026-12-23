from typing import Annotated

from fastapi import APIRouter, Cookie, HTTPException, Request, Response
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError

from app import security
from app.deps import CurrentUser, Db
from app.models import User, UserSession

router = APIRouter(prefix="/api/auth", tags=["auth"])

Username = Annotated[
    str,
    StringConstraints(strip_whitespace=True, to_lower=True, min_length=3, max_length=40, pattern=r"^[\w.-]+$"),
]
DisplayName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


class RegisterIn(BaseModel):
    username: Username
    display_name: DisplayName
    password: str = Field(min_length=8, max_length=128)


class LoginIn(BaseModel):
    username: Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, max_length=40)]
    password: str = Field(max_length=128)


class UserOut(BaseModel):
    id: int
    username: str
    display_name: str
    theme: str
    opening_balance_cents: int
    has_avatar: bool

    @classmethod
    def of(cls, user: User) -> "UserOut":
        return cls(
            id=user.id,
            username=user.username,
            display_name=user.display_name,
            theme=user.theme,
            opening_balance_cents=user.opening_balance_cents,
            has_avatar=user.avatar_mime is not None,
        )


@router.post("/register", status_code=201)
def register(data: RegisterIn, response: Response, db: Db) -> UserOut:
    user = User(
        username=data.username,
        display_name=data.display_name,
        password_hash=security.hasher.hash(data.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Este usuário já existe. Escolha outro.") from None
    security.start_session(db, response, user.id)
    return UserOut.of(user)


@router.post("/login")
def login(data: LoginIn, request: Request, response: Response, db: Db) -> UserOut:
    limiter: security.LoginLimiter = request.app.state.login_limiter
    address = request.client.host if request.client else ""
    if limiter.blocked(data.username, address):
        raise HTTPException(429, "Muitas tentativas. Aguarde 15 minutos e tente de novo.")
    user = db.scalar(select(User).where(User.username == data.username))
    if not security.verify_password(user.password_hash if user else None, data.password):
        limiter.fail(data.username, address)
        raise HTTPException(401, "Usuário ou senha incorretos.")
    limiter.clear(data.username)
    security.start_session(db, response, user.id)
    return UserOut.of(user)


@router.post("/logout", status_code=204)
def logout(
    response: Response, db: Db, token: Annotated[str | None, Cookie(alias=security.COOKIE_NAME)] = None
) -> None:
    if token:
        db.execute(delete(UserSession).where(UserSession.token_hash == security.hash_secret(token)))
        db.commit()
    response.delete_cookie(security.COOKIE_NAME)


@router.get("/me")
def me(user: CurrentUser) -> UserOut:
    return UserOut.of(user)
