import enum
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class DiscountKind(str, enum.Enum):
    """How a code reduces each ticket's price."""

    PERCENT = "percent"  # amount is a whole-number percentage, 1-100
    FIXED = "fixed"  # amount is pounds off each ticket


class DiscountCode(Base):
    """A promo code that lowers ticket prices for one event."""

    __tablename__ = "discount_codes"
    __table_args__ = (
        UniqueConstraint("event_id", "code", name="uq_discount_codes_event_code"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    event_id: Mapped[int] = mapped_column(
        ForeignKey("events.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    # Stored uppercase so matching is case-insensitive.
    code: Mapped[str] = mapped_column(String(40), nullable=False)
    kind: Mapped[DiscountKind] = mapped_column(
        Enum(DiscountKind, name="discount_kind"), nullable=False
    )
    amount: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    max_uses: Mapped[int | None] = mapped_column(Integer)
    # A use is taken when an order is placed and given back if that order is
    # released unpaid.
    uses_count: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0", nullable=False
    )
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="true", nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
