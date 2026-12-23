from datetime import date as Date

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import joinedload

from app.deps import CurrentUser, Db, can_view
from app.fields import PastDate
from app.ledger import card_debt, check_archived, lock_cards
from app.models import InvoicePayment, User
from app.money import PositiveCents
from app.routers.cards import payable_card

router = APIRouter(prefix="/api", tags=["payments"])


class PaymentIn(BaseModel):
    amount_cents: PositiveCents
    date: PastDate


class PaymentOut(BaseModel):
    id: int
    card_id: int
    amount_cents: int
    date: Date
    payer_name: str
    mine: bool

    @classmethod
    def of(cls, payment: InvoicePayment, viewer: User) -> "PaymentOut":
        return cls(
            id=payment.id,
            card_id=payment.card_id,
            amount_cents=payment.amount_cents,
            date=payment.date,
            payer_name=payment.payer.display_name,
            mine=payment.payer_id == viewer.id,
        )


@router.get("/cards/{card_id}/payments")
def list_payments(card_id: int, user: CurrentUser, db: Db) -> list[PaymentOut]:
    card = payable_card(db, user, card_id)
    payments = db.scalars(
        select(InvoicePayment)
        .options(joinedload(InvoicePayment.payer))
        .where(InvoicePayment.card_id == card.id)
        .order_by(InvoicePayment.date.desc(), InvoicePayment.id.desc())
    )
    return [PaymentOut.of(payment, user) for payment in payments]


@router.post("/cards/{card_id}/payments", status_code=201)
def pay_invoice(card_id: int, data: PaymentIn, user: CurrentUser, db: Db) -> PaymentOut:
    card = payable_card(db, user, card_id, lock=True)
    if data.amount_cents > card_debt(db, card.id):
        raise HTTPException(409, "O pagamento é maior que a dívida deste cartão.")
    payment = InvoicePayment(card_id=card.id, payer_id=user.id, **data.model_dump())
    db.add(payment)
    db.commit()
    return PaymentOut.of(payment, user)


@router.delete("/payments/{payment_id}", status_code=204)
def delete_payment(payment_id: int, user: CurrentUser, db: Db) -> None:
    payment = db.scalar(
        select(InvoicePayment).where(InvoicePayment.id == payment_id, InvoicePayment.payer_id == user.id)
    )
    if payment is None:
        raise HTTPException(404, "Pagamento não encontrado.")
    cards = lock_cards(db, [payment.card_id])
    if not can_view(db, user, cards[0].user_id):
        raise HTTPException(409, "O vínculo com este parceiro foi desfeito. O pagamento não pode mais mudar.")
    db.delete(payment)
    check_archived(db, cards)
    db.commit()
