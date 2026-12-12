import enum
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.discount_code import DiscountCode
    from app.models.order_item import OrderItem
    from app.models.registration_question import RegistrationAnswer
    from app.models.ticket import Ticket
    from app.models.user import User


class OrderStatus(str, enum.Enum):
    """Lifecycle of an order.

    An order is created as PENDING with its inventory reserved, then moves to
    PAID once Stripe confirms payment (at which point tickets are issued). If
    payment never completes (the Checkout Session expires or fails) it becomes
    CANCELLED and the reserved inventory is released. A paid order becomes
    REFUNDED once every one of its tickets has been refunded.
    """

    PENDING = "pending"
    PAID = "paid"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"


class Order(Base):
    """A purchase made by a user, grouping one or more issued tickets."""

    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    status: Mapped[OrderStatus] = mapped_column(
        Enum(OrderStatus, name="order_status"),
        default=OrderStatus.PENDING,
        nullable=False,
    )
    total_amount: Mapped[float] = mapped_column(
        Numeric(10, 2), default=0, nullable=False
    )

    # Stripe correlation. Set when a Checkout Session is created for the order;
    # the payment intent is recorded once payment succeeds. Indexed so the
    # webhook can look an order up by its session id if needed.
    stripe_session_id: Mapped[str | None] = mapped_column(
        String(255), unique=True, index=True
    )
    stripe_payment_intent_id: Mapped[str | None] = mapped_column(String(255))

    # Running total refunded through Stripe (refunds are per event, so an order
    # spanning events can be partly refunded while it stays PAID).
    refunded_amount: Mapped[float] = mapped_column(
        Numeric(10, 2), default=0, server_default="0", nullable=False
    )
    refunded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # The discount code used, if any, and how much it took off the order.
    # Item unit prices are already discounted.
    discount_code_id: Mapped[int | None] = mapped_column(
        ForeignKey("discount_codes.id", ondelete="SET NULL"), index=True
    )
    discount: Mapped["DiscountCode | None"] = relationship()
    discount_amount: Mapped[float] = mapped_column(
        Numeric(10, 2), default=0, server_default="0", nullable=False
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    user: Mapped["User"] = relationship(back_populates="orders")

    items: Mapped[list["OrderItem"]] = relationship(
        back_populates="order",
        cascade="all, delete-orphan",
    )

    tickets: Mapped[list["Ticket"]] = relationship(
        back_populates="order",
        cascade="all, delete-orphan",
    )

    registration_answers: Mapped[list["RegistrationAnswer"]] = relationship(
        back_populates="order",
        cascade="all, delete-orphan",
    )

    @property
    def discount_code(self) -> str | None:
        """The text of the code used on this order, if any."""
        return self.discount.code if self.discount is not None else None

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
