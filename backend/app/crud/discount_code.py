from collections.abc import Sequence
from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import delete as sql_delete
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.discount_code import DiscountCode, DiscountKind
from app.schemas.discount_code import (
    DiscountCodeCreate,
    DiscountCodeUpdate,
    normalize_code,
)

_PENNY = Decimal("0.01")


class DiscountCodeError(Exception):
    """A management request broke a discount-code rule."""


class DuplicateCodeError(DiscountCodeError):
    """The event already has a code with this text."""


class CodeInUseError(DiscountCodeError):
    """The code has been used, so it can't be deleted."""


class InvalidDiscountCodeError(Exception):
    """A buyer's code can't be applied. The message is shown to them."""


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _is_past(moment: datetime) -> bool:
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment <= _now()


def get_multi_by_event(db: Session, *, event_id: int) -> Sequence[DiscountCode]:
    stmt = (
        select(DiscountCode)
        .where(DiscountCode.event_id == event_id)
        .order_by(DiscountCode.created_at.desc(), DiscountCode.id.desc())
    )
    return db.scalars(stmt).all()


def get_for_event(db: Session, *, event_id: int, id: int) -> DiscountCode | None:
    """Load a code only if it belongs to the event."""
    stmt = select(DiscountCode).where(
        DiscountCode.id == id, DiscountCode.event_id == event_id
    )
    return db.scalars(stmt).first()


def get_by_code(db: Session, *, event_id: int, code: str) -> DiscountCode | None:
    stmt = select(DiscountCode).where(
        DiscountCode.event_id == event_id,
        DiscountCode.code == normalize_code(code),
    )
    return db.scalars(stmt).first()


def lock_by_code(db: Session, *, event_id: int, code: str) -> DiscountCode | None:
    """Load and lock a code for the rest of the transaction."""
    stmt = (
        select(DiscountCode)
        .where(
            DiscountCode.event_id == event_id,
            DiscountCode.code == normalize_code(code),
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return db.scalars(stmt).first()


def create(db: Session, *, obj_in: DiscountCodeCreate, event_id: int) -> DiscountCode:
    if obj_in.expires_at is not None and _is_past(obj_in.expires_at):
        raise DiscountCodeError("The expiry must be in the future.")
    code = DiscountCode(event_id=event_id, **obj_in.model_dump())
    db.add(code)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise DuplicateCodeError("This event already has that code.")
    db.refresh(code)
    return code


def update(db: Session, *, db_obj: DiscountCode, obj_in: DiscountCodeUpdate) -> DiscountCode:
    changes = obj_in.model_dump(exclude_unset=True)
    if changes.get("is_active", True) is None:
        changes.pop("is_active")  # null means "leave as is" for a flag
    max_uses = changes.get("max_uses")
    if max_uses is not None and max_uses < db_obj.uses_count:
        raise DiscountCodeError(
            f"This code has already been used {db_obj.uses_count} times."
        )
    for field, value in changes.items():
        setattr(db_obj, field, value)
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj


def delete(db: Session, *, db_obj: DiscountCode) -> None:
    """Delete a code that has never been used.

    The use check is part of the DELETE itself, so an order taking a use at
    the same moment (it holds the row lock) can't be followed by deleting it.
    """
    result = db.execute(
        sql_delete(DiscountCode)
        .where(DiscountCode.id == db_obj.id, DiscountCode.uses_count == 0)
        .returning(DiscountCode.id)
    )
    if result.first() is None:
        db.rollback()
        raise CodeInUseError("This code has been used. Switch it off instead.")
    db.commit()


def check_usable(code: DiscountCode | None) -> DiscountCode:
    """Return the code if a buyer can use it now, else raise with the reason."""
    if code is None:
        raise InvalidDiscountCodeError(
            "This discount code isn't valid for this event."
        )
    if not code.is_active:
        raise InvalidDiscountCodeError("This discount code is no longer active.")
    if code.expires_at is not None and _is_past(code.expires_at):
        raise InvalidDiscountCodeError("This discount code has expired.")
    if code.max_uses is not None and code.uses_count >= code.max_uses:
        raise InvalidDiscountCodeError(
            "This discount code has reached its usage limit."
        )
    return code


def discounted_price(code: DiscountCode, price: Decimal) -> Decimal:
    """One ticket's price after the code, never below zero."""
    price = Decimal(price)
    amount = Decimal(code.amount)
    if code.kind is DiscountKind.PERCENT:
        new = (price * (Decimal(100) - amount) / Decimal(100)).quantize(
            _PENNY, rounding=ROUND_HALF_UP
        )
    else:
        new = price - amount
    return max(new, Decimal("0.00")).quantize(_PENNY)
