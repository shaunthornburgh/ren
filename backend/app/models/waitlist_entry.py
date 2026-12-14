from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class WaitlistEntry(Base):
    """A user waiting for a sold-out ticket type to come back into stock.

    The entry is removed when the user is told tickets are available again, or
    when they leave the waitlist.
    """

    __tablename__ = "waitlist_entries"
    __table_args__ = (
        UniqueConstraint(
            "ticket_type_id", "user_id", name="uq_waitlist_entries_type_user"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    ticket_type_id: Mapped[int] = mapped_column(
        ForeignKey("ticket_types.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
