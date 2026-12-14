import logging
from datetime import datetime, timezone
from typing import Annotated

import stripe
from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from sqlalchemy.orm import Session

from app import crud
from app.api.v1.orders import refund_order_for_event
from app.core import email
from app.core import stripe as stripe_service
from app.core.config import settings
from app.core.database import SessionLocal
from app.core.uploads import remove_local_upload, save_image_upload
from app.deps import (
    get_current_active_user,
    get_current_user_optional,
    get_db,
    load_manageable_event,
)
from app.models.event import Event, EventStatus
from app.models.order import OrderStatus
from app.models.user import User, UserRole
from app.schemas.event import (
    EventAnalytics,
    EventCreate,
    EventListRead,
    EventRead,
    EventUpdate,
    OrganizerEventRead,
    validate_location,
)
from app.schemas.guest import GuestRead, GuestTicketLine
from app.schemas.order import RefundRead
from app.schemas.registration_question import RegistrationAnswerRead

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/events", tags=["events"])


def _get_owned_event(
    event_id: int, db: Session, current_user: User
) -> Event:
    """Load an event and assert the caller may manage it (creator/manager/admin)."""
    return load_manageable_event(event_id, db, current_user)


def _assert_calendar_owned(
    calendar_id: int, db: Session, current_user: User
) -> None:
    """Ensure the caller may attach events to the given calendar."""
    calendar = crud.calendar.get(db, id=calendar_id)
    if calendar is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Calendar not found."
        )
    if (
        calendar.owner_id != current_user.id
        and current_user.role is not UserRole.ADMIN
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not own this calendar.",
        )


def _apply_location_update(event: Event, event_in: EventUpdate) -> None:
    """Validate a partial location change against the event's current state.

    The online/in-person rules span four fields, so a payload that touches any
    one of them is checked against the merged result rather than in isolation.
    Untouched events are left alone — rows predating this split may have no
    coordinates, and an unrelated edit (a title, a status) shouldn't fail on
    that. The normalised values are written back onto ``event_in`` so the CRUD
    update persists them.
    """
    fields = {"is_online", "location", "lat", "lng"}
    touched = fields & event_in.model_fields_set
    if not touched:
        return

    merged = {
        field: (
            getattr(event_in, field)
            if field in touched
            else getattr(event, field)
        )
        for field in fields
    }
    # Coordinates belong to one specific place, so they can't be inherited
    # across a change of mode or of address — that would leave the map pinned
    # somewhere the event no longer is. Drop them and let validation demand a
    # fresh pair.
    moved = (
        "is_online" in touched and merged["is_online"] != event.is_online
    ) or ("location" in touched and merged["location"] != event.location)
    if moved:
        for field in ("lat", "lng"):
            if field not in touched:
                merged[field] = None

    try:
        location, lat, lng = validate_location(
            is_online=bool(merged["is_online"]),
            location=merged["location"],
            lat=merged["lat"],
            lng=merged["lng"],
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    event_in.location = location
    event_in.lat = lat
    event_in.lng = lng
    event_in.is_online = bool(merged["is_online"])
    event_in.model_fields_set.update(fields)


def _notify_followers(
    db: Session, event: Event, background_tasks: BackgroundTasks
) -> None:
    """Fan out in-app notifications now and schedule follower emails."""
    batch = crud.notification.notify_new_event(db, event=event)
    if batch is not None and batch.recipient_emails:
        background_tasks.add_task(email.send_new_event_emails, batch)


def _still_cancelled(db: Session, event_id: int) -> bool:
    """Share-lock the event and check it is still cancelled. The lock lasts
    until the caller's next commit or rollback, so a reinstatement waits for
    the order being settled (and then sees its refund) or wins first (and the
    job stops here)."""
    if crud.event.lock_status(db, id=event_id) is EventStatus.CANCELLED:
        return True
    db.rollback()
    logger.info("Event %s is no longer cancelled; stopping its refunds.", event_id)
    return False


def _release_pending_orders(db: Session, event_id: int) -> bool:
    """Expire each pending order's Checkout Session and release it.

    The order is locked (as the checkout endpoint locks it) before its session
    id is read, and stays locked through the expire call and the release. If a
    session can't be expired it may still be paid, so the order is left
    pending for the webhook. Returns False if the event was reinstated.
    """
    for order_id in crud.order.get_event_order_ids(
        db, event_id=event_id, status=OrderStatus.PENDING
    ):
        try:
            if not _still_cancelled(db, event_id):
                return False
            order = crud.order.lock_pending(db, id=order_id)
            if order is None or order.status is not OrderStatus.PENDING:
                db.rollback()
                continue
            if order.stripe_session_id:
                try:
                    stripe_service.expire_checkout_session(order.stripe_session_id)
                except (stripe_service.StripeNotConfiguredError, stripe.error.StripeError) as exc:
                    logger.warning(
                        "Could not expire checkout for order %s: %s",
                        order_id,
                        type(exc).__name__,
                    )
                    db.rollback()  # end the transaction, freeing the locks
                    continue
            crud.order.release(db, order_id=order_id)
        except Exception as exc:  # noqa: BLE001 - keep going with the rest.
            db.rollback()
            logger.error(
                "Could not release order %s of cancelled event %s: %s",
                order_id,
                event_id,
                type(exc).__name__,
            )
    return True


def _refund_paid_orders(db: Session, event_id: int) -> None:
    """Refund each paid order for the event and email its buyer. A failed
    refund leaves the order paid for the host to retry from the guest list."""
    refunded = failed = 0
    for order_id in crud.order.get_event_order_ids(
        db, event_id=event_id, status=OrderStatus.PAID
    ):
        if not _still_cancelled(db, event_id):
            break
        try:
            result = crud.order.refund_for_event(
                db, order_id=order_id, event_id=event_id
            )
        except crud.order.AlreadyRefundedError:
            continue
        except Exception as exc:  # noqa: BLE001 - keep going; host can retry.
            failed += 1
            logger.error(
                "Refund failed for order %s of cancelled event %s: %s",
                order_id,
                event_id,
                type(exc).__name__,
            )
            continue
        refunded += 1
        email.send_refund_email(crud.order.get_refund_email(db, result=result))
    logger.info(
        "Cancelled event %s: %d order(s) refunded, %d failed.",
        event_id,
        refunded,
        failed,
    )


def _settle_cancelled_event(event_id: int) -> None:
    """Background job after an event is cancelled: close its open checkouts,
    then refund every paid order for it and email each buyer.

    Each order is handled on its own (failures are logged by order id and
    error type only), and the job stops if the event is reinstated.
    """
    with SessionLocal() as db:
        if _release_pending_orders(db, event_id):
            _refund_paid_orders(db, event_id)


@router.post(
    "",
    response_model=EventRead,
    status_code=status.HTTP_201_CREATED,
)
def create_event(
    event_in: EventCreate,
    db: Annotated[Session, Depends(get_db)],
    background_tasks: BackgroundTasks,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Event:
    """Create a new event. Any signed-in user can host.

    Every event belongs to a calendar the caller owns. If it's created already
    published, the calendar's followers are notified (in-app + email).
    """
    _assert_calendar_owned(event_in.calendar_id, db, current_user)
    event = crud.event.create(
        db, obj_in=event_in, organizer_id=current_user.id
    )
    if event.status is EventStatus.PUBLISHED:
        _notify_followers(db, event, background_tasks)
    return event


@router.get("", response_model=list[EventListRead])
def list_events(
    db: Annotated[Session, Depends(get_db)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
    upcoming: bool = False,
) -> list[EventListRead]:
    """List published events with each one's lowest ticket price.

    Public, no authentication required. ``upcoming=true`` keeps only events
    that have not ended yet.
    """
    events = crud.event.get_multi(
        db,
        skip=skip,
        limit=limit,
        status=EventStatus.PUBLISHED,
        upcoming_after=datetime.now(timezone.utc) if upcoming else None,
    )
    prices = crud.event.min_prices(db, [e.id for e in events])
    return [
        EventListRead.model_validate(e).model_copy(
            update={"min_price": prices.get(e.id)}
        )
        for e in events
    ]


@router.get("/me", response_model=list[OrganizerEventRead])
def list_my_events(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> list[OrganizerEventRead]:
    """List the caller's own events with sales stats. Any signed-in user.

    Declared before ``/{event_id}`` so the literal ``/me`` path wins.
    """
    rows = crud.event.get_multi_by_organizer_with_stats(
        db, organizer_id=current_user.id
    )
    return [
        OrganizerEventRead(**EventRead.model_validate(event).model_dump(), **stats)
        for event, stats in rows
    ]


@router.get("/{event_id}", response_model=EventRead)
def get_event(
    event_id: int,
    db: Annotated[Session, Depends(get_db)],
) -> Event:
    """Fetch a single event by id. Public."""
    event = crud.event.get(db, id=event_id)
    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Event not found."
        )
    return event


@router.get("/{event_id}/can-manage")
def can_manage_event(
    event_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User | None, Depends(get_current_user_optional)],
) -> dict:
    """What the caller may do with this event (drives the public page's
    Manage and Check-in links).

    ``can_check_in`` follows the same rules as ``POST /check-in``: managers
    plus accepted hosts of either role. Public: anonymous callers get
    ``false`` for both. Never 401s.
    """
    event = crud.event.get(db, id=event_id)
    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Event not found."
        )
    if current_user is None:
        return {"can_manage": False, "can_check_in": False}
    return {
        "can_manage": crud.event_host.can_manage(
            db, event=event, user=current_user
        ),
        "can_check_in": crud.event_host.can_check_in(
            db, event=event, user=current_user
        ),
    }


@router.post("/{event_id}/image", response_model=EventRead)
def upload_event_image(
    event_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    file: Annotated[UploadFile, File()],
) -> Event:
    """Upload a header image (JPG/PNG/WebP, max 10 MB). Owner/manager only."""
    event = _get_owned_event(event_id, db, current_user)
    url = save_image_upload(
        file=file, subdir="events", max_bytes=settings.MAX_EVENT_IMAGE_BYTES
    )
    # Replace any previous header image, then point the event at the new one.
    remove_local_upload(event.image_url)
    return crud.event.update(db, db_obj=event, obj_in=EventUpdate(image_url=url))


@router.delete("/{event_id}/image", response_model=EventRead)
def delete_event_image(
    event_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Event:
    """Clear the event's header image. Owner/manager only."""
    event = _get_owned_event(event_id, db, current_user)
    remove_local_upload(event.image_url)
    return crud.event.update(
        db, db_obj=event, obj_in=EventUpdate(image_url=None)
    )


@router.get("/{event_id}/analytics", response_model=EventAnalytics)
def get_event_analytics(
    event_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> EventAnalytics:
    """Event managers only."""
    event = _get_owned_event(event_id, db, current_user)
    return crud.event.get_analytics(db, event=event)


@router.get("/{event_id}/guests", response_model=list[GuestRead])
def list_event_guests(
    event_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> list[GuestRead]:
    """List people who ordered tickets for this event. Owner (or admin) only."""
    _get_owned_event(event_id, db, current_user)

    guests: list[GuestRead] = []
    for order in crud.order.get_event_guests(db, event_id=event_id):
        # An order may span multiple events; keep only this event's lines.
        lines = [
            GuestTicketLine(
                ticket_type_name=item.ticket_type.name, quantity=item.quantity
            )
            for item in order.items
            if item.ticket_type.event_id == event_id
        ]
        if not lines:
            continue
        answers = [
            RegistrationAnswerRead(
                question_id=answer.question_id,
                label=answer.question.label,
                value=answer.value,
            )
            for answer in order.registration_answers
            if answer.question is not None
            and answer.question.event_id == event_id
        ]
        guests.append(
            GuestRead(
                order_id=order.id,
                status=crud.order.status_for_event(order, event_id),
                created_at=order.created_at,
                email=order.user.email,
                full_name=order.user.full_name,
                total_quantity=sum(line.quantity for line in lines),
                items=lines,
                answers=answers,
            )
        )
    return guests


@router.post(
    "/{event_id}/orders/{order_id}/refund", response_model=RefundRead
)
def refund_guest_order(
    event_id: int,
    order_id: int,
    db: Annotated[Session, Depends(get_db)],
    background_tasks: BackgroundTasks,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> RefundRead:
    """Refund a guest's order for this event. Event managers (or admin) only."""
    _get_owned_event(event_id, db, current_user)
    return refund_order_for_event(
        db, background_tasks, order_id=order_id, event_id=event_id
    )


@router.put("/{event_id}", response_model=EventRead)
def update_event(
    event_id: int,
    event_in: EventUpdate,
    db: Annotated[Session, Depends(get_db)],
    background_tasks: BackgroundTasks,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Event:
    """Update an event. Owner (or admin) only.

    When an event first transitions to *published*, its calendar's followers
    are notified (in-app + email). Moving it to *cancelled* refunds every paid
    order and emails the buyers (in the background); once anyone has been
    refunded it can't leave *cancelled*.
    """
    event = _get_owned_event(event_id, db, current_user)

    # calendar_id can be re-pointed but never cleared (it's required). Only a
    # move needs ownership of the target calendar; resending the current one
    # (as the edit form does) must not lock out co-host managers.
    if "calendar_id" in event_in.model_fields_set:
        if event_in.calendar_id is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="calendar_id cannot be null.",
            )
        if event_in.calendar_id != event.calendar_id:
            _assert_calendar_owned(event_in.calendar_id, db, current_user)

    _apply_location_update(event, event_in)

    was_cancelled = event.status is EventStatus.CANCELLED
    if (
        was_cancelled
        and event_in.status is not None
        and event_in.status is not EventStatus.CANCELLED
        # Lock first so the cancellation job can't refund between this check
        # and the status change (it share-locks the event per order).
        and crud.event.lock_status(db, id=event.id, for_update=True)
        is EventStatus.CANCELLED
        and crud.order.event_has_refunds(db, event_id=event.id)
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ticket holders have been refunded, so this event can't be reinstated.",
        )

    was_published = event.status is EventStatus.PUBLISHED
    event = crud.event.update(db, db_obj=event, obj_in=event_in)

    if not was_published and event.status is EventStatus.PUBLISHED:
        _notify_followers(db, event, background_tasks)
    if not was_cancelled and event.status is EventStatus.CANCELLED:
        background_tasks.add_task(_settle_cancelled_event, event.id)
    return event
