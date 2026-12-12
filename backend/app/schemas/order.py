from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.order import OrderStatus
from app.schemas.discount_code import normalize_code
from app.schemas.registration_question import RegistrationAnswerInput
from app.schemas.ticket import TicketRead


class OrderItemCreate(BaseModel):
    """A single line in a purchase: how many of a given ticket type to buy."""

    ticket_type_id: int
    quantity: int = Field(ge=1)


class OrderCreate(BaseModel):
    """Payload to create an order. Buyer is inferred from the token."""

    items: list[OrderItemCreate] = Field(min_length=1)
    answers: list[RegistrationAnswerInput] = []
    discount_code: str | None = Field(default=None, max_length=40)

    @field_validator("discount_code", mode="before")
    @classmethod
    def _normalize_code(cls, value: object) -> object:
        if isinstance(value, str):
            return normalize_code(value) or None
        return value


class OrderItemRead(BaseModel):
    """A purchased line on an order (issued tickets follow once paid)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    ticket_type_id: int
    quantity: int
    unit_price: Decimal


class OrderEventRead(BaseModel):
    """An event an order has tickets for, as shown to the buyer."""

    event_id: int
    title: str
    start_datetime: datetime
    can_refund: bool


class RefundRequest(BaseModel):
    """Which of the order's events the buyer is refunding."""

    event_id: int


class OrderRead(BaseModel):
    """Order representation returned to clients.

    ``tickets`` is empty until payment succeeds; ``items`` always reflects what
    was ordered.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    status: OrderStatus
    total_amount: Decimal
    refunded_amount: Decimal
    refunded_at: datetime | None = None
    discount_code: str | None = None
    discount_amount: Decimal
    user_id: int
    items: list[OrderItemRead] = []
    tickets: list[TicketRead]
    # Filled in by GET /my-orders only.
    events: list[OrderEventRead] = []
    created_at: datetime
    updated_at: datetime


class RefundRead(BaseModel):
    """Result of refunding an order's tickets for one event."""

    order_id: int
    event_id: int
    amount_refunded: Decimal
    order_status: OrderStatus


class CheckoutSessionRead(BaseModel):
    """Stripe Checkout Session details the client redirects the buyer to."""

    checkout_url: str
    session_id: str
