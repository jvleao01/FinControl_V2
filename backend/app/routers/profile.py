from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Response, UploadFile
from pydantic import BaseModel, Field

from app.deps import CurrentUser, Db
from app.images import read_image
from app.models import User
from app.money import MAX_CENTS
from app.routers.auth import DisplayName, UserOut

router = APIRouter(prefix="/api/profile", tags=["profile"])


class ProfileIn(BaseModel):
    # Padrao None significa "nao enviado"; null explicito e recusado.
    display_name: DisplayName = None
    theme: Literal["dark", "light"] = None
    opening_balance_cents: Annotated[int, Field(ge=-MAX_CENTS, le=MAX_CENTS)] = None


def avatar_response(user: User) -> Response:
    if user.avatar_mime is None:
        raise HTTPException(404, "Nenhuma foto cadastrada.")
    return Response(user.avatar, media_type=user.avatar_mime, headers={"Cache-Control": "private, no-cache"})


@router.patch("")
def update(data: ProfileIn, user: CurrentUser, db: Db) -> UserOut:
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    db.commit()
    return UserOut.of(user)


@router.put("/avatar", status_code=204)
def set_avatar(file: UploadFile, user: CurrentUser, db: Db) -> None:
    user.avatar, user.avatar_mime = read_image(file, 512)
    db.commit()


@router.get("/avatar")
def get_avatar(user: CurrentUser) -> Response:
    return avatar_response(user)


@router.delete("/avatar", status_code=204)
def delete_avatar(user: CurrentUser, db: Db) -> None:
    user.avatar = user.avatar_mime = None
    db.commit()
