import logging
from collections import defaultdict
from collections.abc import Iterable

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.email import WaitlistEmail
from app.models.event import Event, EventStatus
from app.models.notification import Notification, NotificationType
from app.models.ticket_type import TicketType
from app.models.user import User
from app.models.waitlist_entry import WaitlistEntry

logger = logging.getLogger(__name__)

# Length of Notification.title.
TITLE_MAX = 255


def join(db: Session, *, ticket_type_id: int, user_id: int) -> None:
    """Add the user to a ticket type's waitlist. Joining twice is a no-op."""
    db.execute(
        insert(WaitlistEntry)
        .values(ticket_type_id=ticket_type_id, user_id=user_id)
        .on_conflict_do_nothing(
            index_elements=[WaitlistEntry.ticket_type_id, WaitlistEntry.user_id]
        )
    )
    db.commit()


def leave(db: Session, *, ticket_type_id: int, user_id: int) -> None:
    """Remove the user from a ticket type's waitlist, if they're on it."""
    db.execute(
        delete(WaitlistEntry).where(
            WaitlistEntry.ticket_type_id == ticket_type_id,
            WaitlistEntry.user_id == user_id,
        )
    )
    db.commit()


def ticket_type_ids_for_user(db: Session, *, event_id: int, user_id: int) -> list[int]:
    """The event's ticket types the user is waiting for."""
    stmt = (
        select(WaitlistEntry.ticket_type_id)
        .join(TicketType, TicketType.id == WaitlistEntry.ticket_type_id)
        .where(TicketType.event_id == event_id, WaitlistEntry.user_id == user_id)
        .order_by(WaitlistEntry.ticket_type_id)
    )
    return list(db.scalars(stmt).all())


def counts_for_event(db: Session, *, event_id: int) -> list[tuple[int, int]]:
    """``(ticket_type_id, waiting)`` for each of the event's types with waiters."""
    stmt = (
        select(WaitlistEntry.ticket_type_id, func.count(WaitlistEntry.id))
        .join(TicketType, TicketType.id == WaitlistEntry.ticket_type_id)
        .where(TicketType.event_id == event_id)
        .group_by(WaitlistEntry.ticket_type_id)
        .order_by(WaitlistEntry.ticket_type_id)
    )
    return [(tt_id, count) for tt_id, count in db.execute(stmt).all()]


def claim_available(db: Session, *, ticket_type_ids: Iterable[int]) -> list[WaitlistEmail]:
    """Take everyone off the waitlists of these ticket types that are back in
    stock, notify them in-app, and return the emails to send.

    Only types with stock on a published event that hasn't started count. The
    entries are removed with one ``DELETE ... RETURNING``, so two stock changes
    at once can't notify the same person twice.
    """
    waiters = _claim_waiters(db, set(ticket_type_ids))
    if not waiters:
        db.rollback()
        return []
    batches = _notify(db, waiters)
    db.commit()
    logger.info(
        "Waitlist: notified %d waiter(s) across %d ticket type(s).",
        sum(len(uids) for uids in waiters.values()),
        len(waiters),
    )
    return batches


def _claim_waiters(db: Session, ids: set[int]) -> dict[int, list[int]]:
    """Delete and return the waiters of the given types that are bookable now."""
    if not ids:
        return {}
    available = (
        select(TicketType.id)
        .join(Event, Event.id == TicketType.event_id)
        .where(
            TicketType.id.in_(ids),
            TicketType.quantity_available > 0,
            Event.status == EventStatus.PUBLISHED,
            Event.start_datetime > func.now(),
        )
    )
    claimed = db.execute(
        delete(WaitlistEntry)
        .where(WaitlistEntry.ticket_type_id.in_(available))
        .returning(WaitlistEntry.ticket_type_id, WaitlistEntry.user_id)
    ).all()
    waiters: dict[int, list[int]] = defaultdict(list)
    for tt_id, user_id in claimed:
        waiters[tt_id].append(user_id)
    return waiters


def _notify(db: Session, waiters: dict[int, list[int]]) -> list[WaitlistEmail]:
    """Add an in-app notification per waiter and build one email batch per type."""
    types = {
        tt.id: tt
        for tt in db.scalars(select(TicketType).where(TicketType.id.in_(waiters)))
    }
    user_ids = {uid for uids in waiters.values() for uid in uids}
    users = {u.id: u for u in db.scalars(select(User).where(User.id.in_(user_ids)))}

    batches: list[WaitlistEmail] = []
    for tt_id, uids in waiters.items():
        tt = types[tt_id]
        event = tt.event
        db.add_all(
            Notification(
                user_id=uid,
                type=NotificationType.WAITLIST_AVAILABLE,
                # Titles can be 255 characters, so the prefix could overflow.
                title=f"Tickets available: {event.title}"[:TITLE_MAX],
                message=(
                    f"{tt.name} tickets are available again. Book soon, they go "
                    "to whoever books first."
                ),
                event_id=event.id,
            )
            for uid in uids
        )
        batches.append(
            WaitlistEmail(
                event_id=event.id,
                event_title=event.title,
                ticket_type_name=tt.name,
                recipients=[
                    (users[uid].email, users[uid].full_name)
                    for uid in uids
                    if uid in users and users[uid].is_active
                ],
            )
        )
    return batches
