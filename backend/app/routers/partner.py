import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, StringConstraints
from sqlalchemy import delete, select

from app.deps import CurrentUser, Db, active_partner, active_partnership
from app.models import PartnerInvite, Partnership, User, utcnow
from app.routers.profile import avatar_response
from app.security import hash_secret

router = APIRouter(prefix="/api/partner", tags=["partner"])

# Sem caracteres faceis de confundir (0/O, 1/I/L).
ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
INVITE_LIFETIME = timedelta(hours=24)


class AcceptIn(BaseModel):
    code: Annotated[str, StringConstraints(strip_whitespace=True, to_upper=True, max_length=20)]


class InviteOut(BaseModel):
    code: str
    expires_at: datetime


class PartnerOut(BaseModel):
    id: int
    display_name: str
    has_avatar: bool


class PartnerState(BaseModel):
    partner: PartnerOut | None

    @classmethod
    def of(cls, partner: User | None) -> "PartnerState":
        if partner is None:
            return cls(partner=None)
        return cls(
            partner=PartnerOut(
                id=partner.id, display_name=partner.display_name, has_avatar=partner.avatar_mime is not None
            )
        )


def require_single(db: Db, user: User) -> None:
    if active_partnership(db, user.id):
        raise HTTPException(409, "Você já tem um parceiro. Desfaça o vínculo atual primeiro.")


def drop_open_invites(db: Db, *user_ids: int) -> None:
    db.execute(
        delete(PartnerInvite).where(PartnerInvite.user_id.in_(user_ids), PartnerInvite.used_at.is_(None))
    )


@router.get("")
def get_partner(user: CurrentUser, db: Db) -> PartnerState:
    return PartnerState.of(active_partner(db, user))


@router.post("/invite", status_code=201)
def invite(user: CurrentUser, db: Db) -> InviteOut:
    require_single(db, user)
    drop_open_invites(db, user.id)
    code = "".join(secrets.choice(ALPHABET) for _ in range(10))
    expires_at = utcnow() + INVITE_LIFETIME
    db.add(PartnerInvite(user_id=user.id, code_hash=hash_secret(code), expires_at=expires_at))
    db.commit()
    return InviteOut(code=code, expires_at=expires_at.replace(tzinfo=UTC))


@router.post("/accept")
def accept(data: AcceptIn, user: CurrentUser, db: Db) -> PartnerState:
    found = db.scalar(
        select(PartnerInvite).where(
            PartnerInvite.code_hash == hash_secret(data.code),
            PartnerInvite.used_at.is_(None),
            PartnerInvite.expires_at > utcnow(),
        )
    )
    if found is None:
        raise HTTPException(404, "Código inválido ou expirado. Peça um novo.")
    if found.user_id == user.id:
        raise HTTPException(409, "Este código é seu. Envie para o seu parceiro.")
    # Trava os dois usuarios para impedir dois vinculos ao mesmo tempo.
    ids = sorted((user.id, found.user_id))
    db.scalars(select(User.id).where(User.id.in_(ids)).order_by(User.id).with_for_update()).all()
    require_single(db, user)
    if active_partnership(db, found.user_id):
        raise HTTPException(409, "Quem enviou este código já tem um parceiro.")
    found.used_at = utcnow()
    db.add(Partnership(user_a_id=found.user_id, user_b_id=user.id))
    db.flush()
    drop_open_invites(db, *ids)
    db.commit()
    return PartnerState.of(active_partner(db, user))


@router.get("/avatar")
def partner_avatar(user: CurrentUser, db: Db) -> Response:
    partner = active_partner(db, user)
    if partner is None:
        raise HTTPException(404, "Você não tem um parceiro vinculado.")
    return avatar_response(partner)


@router.delete("", status_code=204)
def unlink(user: CurrentUser, db: Db) -> None:
    if link := active_partnership(db, user.id):
        link.ended_at = utcnow()
        db.commit()
