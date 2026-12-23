from typing import Annotated, Literal

from fastapi import APIRouter, Form, HTTPException, Response, UploadFile
from pydantic import BaseModel, Field, StringConstraints, field_validator
from sqlalchemy import select

from app.catalog import BANKS, CATEGORIES
from app.deps import CurrentUser, Db, ViewOwner, can_view
from app.images import read_image
from app.ledger import card_debt
from app.models import Card, CustomBank, User

router = APIRouter(prefix="/api", tags=["cards"])

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]
Day = Annotated[int, Field(ge=1, le=31)]
Tier = Literal["standard", "black"]


class BankOut(BaseModel):
    slug: str | None = None
    custom_bank_id: int | None = None
    name: str
    color: str
    logo_url: str
    logo_on_color: bool = False

    @classmethod
    def custom(cls, bank: CustomBank) -> "BankOut":
        return cls(
            custom_bank_id=bank.id, name=bank.name, color=bank.color, logo_url=f"/api/banks/{bank.id}/logo"
        )

    @classmethod
    def of_card(cls, card: Card) -> "BankOut":
        if card.custom_bank:
            return cls.custom(card.custom_bank)
        return cls(**vars(BANKS[card.bank_slug]))


class CardIn(BaseModel):
    bank_slug: str | None = None
    custom_bank_id: int | None = None
    nickname: Name
    tier: Tier = "standard"
    closing_day: Day
    due_day: Day

    @field_validator("bank_slug")
    @classmethod
    def known_bank(cls, slug: str | None) -> str | None:
        if slug is not None and slug not in BANKS:
            raise ValueError("banco desconhecido.")
        return slug


class CardPatch(BaseModel):
    nickname: Name = None
    tier: Tier = None
    closing_day: Day = None
    due_day: Day = None


class CardOut(BaseModel):
    id: int
    nickname: str
    tier: str
    closing_day: int
    due_day: int
    bank: BankOut

    @classmethod
    def of(cls, card: Card) -> "CardOut":
        return cls(
            id=card.id,
            nickname=card.nickname,
            tier=card.tier,
            closing_day=card.closing_day,
            due_day=card.due_day,
            bank=BankOut.of_card(card),
        )


def own_card(db: Db, user: User, card_id: int, lock: bool = False) -> Card:
    query = select(Card).where(Card.id == card_id, Card.user_id == user.id, Card.archived.is_(False))
    card = db.scalar(query.with_for_update(of=Card) if lock else query)
    if card is None:
        raise HTTPException(404, "Cartão não encontrado.")
    return card


def payable_card(db: Db, user: User, card_id: int, lock: bool = False) -> Card:
    """Cartao proprio ou do parceiro ativo: pode ver e registrar pagamentos."""
    card = db.get(Card, card_id)
    if card is None or not can_view(db, user, card.user_id):
        raise HTTPException(404, "Cartão não encontrado.")
    return own_card(db, db.get(User, card.user_id), card_id, lock)


@router.get("/categories")
def categories(_user: CurrentUser) -> list[dict[str, str]]:
    return [{"slug": slug, "name": name} for slug, name in CATEGORIES.items()]


@router.get("/banks")
def banks(user: CurrentUser, db: Db) -> list[BankOut]:
    custom = db.scalars(select(CustomBank).where(CustomBank.user_id == user.id).order_by(CustomBank.name))
    return [BankOut(**vars(bank)) for bank in BANKS.values()] + [BankOut.custom(bank) for bank in custom]


@router.post("/banks", status_code=201)
def create_bank(
    name: Annotated[Name, Form()],
    color: Annotated[str, Form(pattern=r"^#[0-9a-fA-F]{6}$")],
    logo: UploadFile,
    user: CurrentUser,
    db: Db,
) -> BankOut:
    data, mime = read_image(logo, 256)
    bank = CustomBank(user_id=user.id, name=name, color=color, logo=data, logo_mime=mime)
    db.add(bank)
    db.commit()
    return BankOut.custom(bank)


@router.get("/banks/{bank_id}/logo")
def bank_logo(bank_id: int, user: CurrentUser, db: Db) -> Response:
    bank = db.get(CustomBank, bank_id)
    if bank is None or not can_view(db, user, bank.user_id):
        raise HTTPException(404, "Banco não encontrado.")
    return Response(bank.logo, media_type=bank.logo_mime, headers={"Cache-Control": "private, max-age=86400"})


@router.get("/cards")
def list_cards(owner: ViewOwner, db: Db) -> list[CardOut]:
    cards = db.scalars(select(Card).where(Card.user_id == owner.id, Card.archived.is_(False)).order_by(Card.id))
    return [CardOut.of(card) for card in cards]


@router.post("/cards", status_code=201)
def create_card(data: CardIn, user: CurrentUser, db: Db) -> CardOut:
    if (data.bank_slug is None) == (data.custom_bank_id is None):
        raise HTTPException(422, "Escolha um banco para o cartão.")
    if data.custom_bank_id is not None:
        bank = db.get(CustomBank, data.custom_bank_id)
        if bank is None or bank.user_id != user.id:
            raise HTTPException(404, "Banco não encontrado.")
    card = Card(user_id=user.id, **data.model_dump())
    db.add(card)
    db.commit()
    return CardOut.of(card)


@router.patch("/cards/{card_id}")
def update_card(card_id: int, data: CardPatch, user: CurrentUser, db: Db) -> CardOut:
    card = own_card(db, user, card_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(card, field, value)
    db.commit()
    return CardOut.of(card)


@router.delete("/cards/{card_id}", status_code=204)
def archive_card(card_id: int, user: CurrentUser, db: Db) -> None:
    card = own_card(db, user, card_id, lock=True)
    if card_debt(db, card.id) > 0:
        raise HTTPException(409, "Quite a fatura deste cartão antes de excluir.")
    card.archived = True
    db.commit()
