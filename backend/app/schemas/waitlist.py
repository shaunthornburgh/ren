from pydantic import BaseModel


class WaitlistJoinRead(BaseModel):
    """The ticket type the caller is now waiting for."""

    ticket_type_id: int


class MyWaitlistRead(BaseModel):
    """Which of an event's ticket types the caller is waiting for."""

    ticket_type_ids: list[int]


class WaitlistCountRead(BaseModel):
    """How many people are waiting for one ticket type (managers only)."""

    ticket_type_id: int
    waiting: int
