import logging
from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app import crud
from app.core import email
from app.deps import get_current_active_user, get_db, load_manageable_event
from app.models.event import Event, EventStatus
from app.models.ticket_type import TicketType
from app.models.user import User
from app.schemas.waitlist import MyWaitlistRead, WaitlistCountRead, WaitlistJoinRead

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/events", tags=["waitlist"])


def notify_waitlist(
    db: Session, background_tasks: BackgroundTasks, ticket_type_ids: list[int]
) -> None:
    """Tell everyone waiting on these ticket types if they're back in stock.

    Call after the stock change has been committed. A failure here is logged
    and swallowed: the refund, release or stock change it follows has already
    happened, so the request must still succeed.
    """
    try:
        batches = crud.waitlist.claim_available(db, ticket_type_ids=ticket_type_ids)
    except Exception as exc:  # noqa: BLE001 - never undo the committed change.
        db.rollback()
        logger.error(
            "Waitlist notify failed for ticket types %s: %s",
            sorted(set(ticket_type_ids)),
            type(exc).__name__,
        )
        return
    if batches:
        background_tasks.add_task(email.send_waitlist_emails, batches)


def _get_event_or_404(db: Session, event_id: int) -> Event:
    event = crud.event.get(db, id=event_id)
    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Event not found."
        )
    return event


def _get_ticket_type_or_404(db: Session, event_id: int, ticket_type_id: int) -> TicketType:
    _get_event_or_404(db, event_id)
    ticket_type = crud.ticket_type.get(db, id=ticket_type_id)
    if ticket_type is None or ticket_type.event_id != event_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Ticket type not found."
        )
    return ticket_type


@router.post(
    "/{event_id}/ticket-types/{ticket_type_id}/waitlist",
    response_model=WaitlistJoinRead,
)
def join_waitlist(
    event_id: int,
    ticket_type_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> WaitlistJoinRead:
    """Join a sold-out ticket type's waitlist. Signed-in user; joining twice is fine."""
    ticket_type = _get_ticket_type_or_404(db, event_id, ticket_type_id)
    event = ticket_type.event
    if (
        event.status is not EventStatus.PUBLISHED
        or event.start_datetime <= datetime.now(timezone.utc)
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This event isn't open for bookings.",
        )
    if ticket_type.quantity_available > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tickets are still available for this ticket type.",
        )
    crud.waitlist.join(db, ticket_type_id=ticket_type.id, user_id=current_user.id)
    return WaitlistJoinRead(ticket_type_id=ticket_type.id)


@router.delete(
    "/{event_id}/ticket-types/{ticket_type_id}/waitlist",
    status_code=status.HTTP_204_NO_CONTENT,
)
def leave_waitlist(
    event_id: int,
    ticket_type_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Response:
    """Leave a ticket type's waitlist. Signed-in user; fine if not on it."""
    ticket_type = _get_ticket_type_or_404(db, event_id, ticket_type_id)
    crud.waitlist.leave(db, ticket_type_id=ticket_type.id, user_id=current_user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{event_id}/waitlist/me", response_model=MyWaitlistRead)
def my_waitlist(
    event_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> MyWaitlistRead:
    """Which of this event's ticket types the caller is waiting for."""
    _get_event_or_404(db, event_id)
    return MyWaitlistRead(
        ticket_type_ids=crud.waitlist.ticket_type_ids_for_user(
            db, event_id=event_id, user_id=current_user.id
        )
    )


@router.get("/{event_id}/waitlist", response_model=list[WaitlistCountRead])
def waitlist_counts(
    event_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> list[WaitlistCountRead]:
    """How many people wait on each ticket type. Event managers only."""
    load_manageable_event(event_id, db, current_user)
    return [
        WaitlistCountRead(ticket_type_id=tt_id, waiting=count)
        for tt_id, count in crud.waitlist.counts_for_event(db, event_id=event_id)
    ]
