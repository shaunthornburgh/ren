from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app import crud
from app.api.v1.waitlist import notify_waitlist
from app.deps import get_current_active_user, get_db, load_manageable_event
from app.models.event import Event
from app.models.ticket_type import TicketType
from app.models.user import User
from app.schemas.ticket_type import (
    TicketTypeCreate,
    TicketTypeRead,
    TicketTypeUpdate,
)

router = APIRouter(prefix="/events", tags=["ticket-types"])


def _get_event_or_404(event_id: int, db: Session) -> Event:
    """Load an event or raise 404."""
    event = crud.event.get(db, id=event_id)
    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Event not found."
        )
    return event


def _get_owned_event(event_id: int, db: Session, current_user: User) -> Event:
    """Load an event and assert the caller may manage it."""
    return load_manageable_event(event_id, db, current_user)


@router.get("/{event_id}/ticket-types", response_model=list[TicketTypeRead])
def list_ticket_types(
    event_id: int,
    db: Annotated[Session, Depends(get_db)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
) -> list[TicketType]:
    """List ticket types for an event. Public, no authentication required."""
    _get_event_or_404(event_id, db)
    return list(
        crud.ticket_type.get_multi_by_event(
            db, event_id=event_id, skip=skip, limit=limit
        )
    )


@router.post(
    "/{event_id}/ticket-types",
    response_model=TicketTypeRead,
    status_code=status.HTTP_201_CREATED,
)
def create_ticket_type(
    event_id: int,
    ticket_type_in: TicketTypeCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> TicketType:
    """Create a ticket type for an event. Event owner (or admin) only."""
    _get_owned_event(event_id, db, current_user)
    return crud.ticket_type.create(db, obj_in=ticket_type_in, event_id=event_id)


@router.put(
    "/{event_id}/ticket-types/{ticket_type_id}",
    response_model=TicketTypeRead,
)
def update_ticket_type(
    event_id: int,
    ticket_type_id: int,
    ticket_type_in: TicketTypeUpdate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    background_tasks: BackgroundTasks,
) -> TicketType:
    """Update a ticket type. Event managers only.

    Raising the quantity tells anyone on the waitlist that tickets are back.
    """
    _get_owned_event(event_id, db, current_user)
    ticket_type = crud.ticket_type.get(db, id=ticket_type_id)
    if ticket_type is None or ticket_type.event_id != event_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket type not found.",
        )
    updated = crud.ticket_type.update(
        db, db_obj=ticket_type, obj_in=ticket_type_in
    )
    notify_waitlist(db, background_tasks, [updated.id])
    return updated
