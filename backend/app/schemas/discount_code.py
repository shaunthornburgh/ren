from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.discount_code import DiscountKind

CODE_PATTERN = r"^[A-Za-z0-9_-]{3,40}$"


def normalize_code(value: str) -> str:
    """Codes match case-insensitively, so they're stored and compared uppercase."""
    return value.strip().upper()


class DiscountCodeCreate(BaseModel):
    """Payload to create a code. The event is taken from the path."""

    code: str = Field(pattern=CODE_PATTERN)
    kind: DiscountKind
    amount: Decimal = Field(gt=0, le=10000, max_digits=10, decimal_places=2)
    max_uses: int | None = Field(default=None, ge=1)
    expires_at: datetime | None = None

    @field_validator("code", mode="before")
    @classmethod
    def _normalize(cls, value: object) -> object:
        return normalize_code(value) if isinstance(value, str) else value

    @model_validator(mode="after")
    def _check_percent(self) -> "DiscountCodeCreate":
        if self.kind is DiscountKind.PERCENT and (
            self.amount > 100 or self.amount != self.amount.to_integral_value()
        ):
            raise ValueError("A percentage must be a whole number from 1 to 100.")
        return self


class DiscountCodeUpdate(BaseModel):
    """Partial update. Only fields that were sent change; null clears a limit."""

    max_uses: int | None = Field(default=None, ge=1)
    expires_at: datetime | None = None
    is_active: bool | None = None


class DiscountCodeRead(BaseModel):
    """A discount code as shown to the event's managers."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    kind: DiscountKind
    amount: Decimal
    max_uses: int | None
    uses_count: int
    expires_at: datetime | None
    is_active: bool
    created_at: datetime


class DiscountCheckRequest(BaseModel):
    """A code a buyer wants to apply."""

    code: str = Field(min_length=1, max_length=40)


class DiscountCheckRead(BaseModel):
    """The terms of a valid code, so the booking box can preview the total."""

    code: str
    kind: DiscountKind
    amount: Decimal
