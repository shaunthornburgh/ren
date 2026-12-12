import logging
from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import exists, select
from sqlalchemy.orm import Session, selectinload

from app.core import stripe as stripe_service
from app.crud import discount_code as discount_crud
from app.crud.discount_code import InvalidDiscountCodeError
from app.core.email import (
    ConfirmationEvent,
    ConfirmationTicket,
    OrderConfirmationEmail,
    RefundEmail,
)
from app.models.discount_code import DiscountCode
from app.models.event import Event, EventStatus
from app.models.order import Order, OrderStatus
from app.models.order_item import OrderItem
from app.models.registration_question import (
    RegistrationAnswer,
    RegistrationQuestion,
)
from app.models.ticket import Ticket, TicketStatus, generate_ticket_code
from app.models.ticket_type import TicketType
from app.models.user import User
from app.schemas.order import OrderCreate

logger = logging.getLogger(__name__)


class OrderError(Exception):
    """Base class for business-rule failures while placing an order."""


class TicketTypeNotFoundError(OrderError):
    """A requested ticket type does not exist."""


class QuantityExceedsMaxError(OrderError):
    """Requested quantity exceeds the ticket type's max_per_order."""


class InsufficientStockError(OrderError):
    """Not enough inventory remains to satisfy the request."""


class MissingRequiredAnswerError(OrderError):
    """A required registration question was left unanswered."""


class InvalidQuestionError(OrderError):
    """An answer references a question that doesn't belong to this order."""


class BelowCardMinimumError(OrderError):
    """The order costs something, but less than Stripe can charge."""


# Stripe's smallest charge in GBP.
CARD_MINIMUM = Decimal("0.30")


class EventNotOnSaleError(OrderError):
    """A requested ticket type belongs to a cancelled event."""


class OrderNotFoundError(OrderError):
    """The order doesn't exist or has no tickets for the given event."""


class OrderNotRefundableError(OrderError):
    """The order can't be refunded for the given event."""


class AlreadyRefundedError(OrderNotRefundableError):
    """The order's tickets for the event have already been refunded."""


@dataclass
class RefundResult:
    """Outcome of :func:`refund_for_event`."""

    order: Order
    event_id: int
    amount: Decimal


def _event_tickets(order: Order, event_id: int) -> list[Ticket]:
    """The order's tickets (any status) whose ticket type belongs to the event."""
    return [t for t in order.tickets if t.ticket_type.event_id == event_id]


def self_refund_block_reason(order: Order, event: Event) -> str | None:
    """Why the buyer can't refund this order for this event themselves, or None.

    Buyers may refund a paid order until the event starts, as long as none of
    its tickets for the event has been checked in. Hosts aren't bound by this.
    Needs ``order.tickets`` (and their types) loaded.
    """
    tickets = _event_tickets(order, event.id)
    if order.status is not OrderStatus.PAID or not any(
        t.status is not TicketStatus.CANCELLED for t in tickets
    ):
        return "This order has nothing left to refund for this event."
    if datetime.now(timezone.utc) >= event.start_datetime:
        return "This event has started, so please contact the host about a refund."
    if any(t.status is TicketStatus.USED for t in tickets):
        return "A ticket on this order has been checked in, so it can't be refunded."
    return None


def get(db: Session, *, id: int) -> Order | None:
    """Fetch a single order with its items (and their ticket types) loaded."""
    stmt = (
        select(Order)
        .where(Order.id == id)
        .options(
            selectinload(Order.items).selectinload(OrderItem.ticket_type),
            selectinload(Order.tickets),
        )
    )
    return db.scalars(stmt).first()


def lock_pending(db: Session, *, id: int) -> Order | None:
    """Lock an order row (re-read under the lock) with its lines, ticket types
    and events loaded, for work that must not race a status change: opening a
    Checkout Session, or releasing the order when its event is cancelled. The
    lock lasts until the caller commits or rolls back."""
    return db.scalars(
        select(Order)
        .where(Order.id == id)
        .options(
            selectinload(Order.items)
            .selectinload(OrderItem.ticket_type)
            .selectinload(TicketType.event)
        )
        .with_for_update(of=Order)
        .execution_options(populate_existing=True)
    ).first()


def get_confirmation_email(
    db: Session, *, order_id: int
) -> OrderConfirmationEmail | None:
    """Plain data for a paid order's confirmation email, or None if not paid.

    Groups the order's non-cancelled tickets by event (soonest event first,
    tickets by id) with everything eager-loaded up front.
    """
    order = db.scalars(
        select(Order)
        .where(Order.id == order_id)
        .options(
            selectinload(Order.user),
            selectinload(Order.tickets)
            .selectinload(Ticket.ticket_type)
            .selectinload(TicketType.event),
        )
    ).first()
    if order is None or order.status is not OrderStatus.PAID:
        return None

    by_event: dict[int, ConfirmationEvent] = {}
    for ticket in sorted(order.tickets, key=lambda t: t.id):
        if ticket.status is TicketStatus.CANCELLED:
            continue
        event = ticket.ticket_type.event
        entry = by_event.get(event.id)
        if entry is None:
            entry = by_event[event.id] = ConfirmationEvent(
                event_id=event.id,
                title=event.title,
                start=event.start_datetime,
                end=event.end_datetime,
                location=event.location,
                is_online=event.is_online,
                tickets=[],
            )
        entry.tickets.append(
            ConfirmationTicket(type_name=ticket.ticket_type.name, code=ticket.code)
        )

    return OrderConfirmationEmail(
        order_id=order.id,
        to=order.user.email,
        buyer_name=order.user.full_name,
        total_amount=order.total_amount,
        events=sorted(by_event.values(), key=lambda e: e.start),
    )


def get_multi_by_user(
    db: Session,
    *,
    user_id: int,
    skip: int = 0,
    limit: int = 100,
) -> Sequence[Order]:
    """List a user's orders (newest first), with tickets and each line's event
    eagerly loaded."""
    stmt = (
        select(Order)
        .where(Order.user_id == user_id)
        .options(
            selectinload(Order.items)
            .selectinload(OrderItem.ticket_type)
            .selectinload(TicketType.event),
            selectinload(Order.tickets).selectinload(Ticket.ticket_type),
            selectinload(Order.discount),
        )
        .order_by(Order.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    return db.scalars(stmt).all()


def get_event_guests(db: Session, *, event_id: int) -> Sequence[Order]:
    """List orders containing tickets for an event (organizer's guest list).

    Newest first, with the buyer and the order's items (and their ticket types)
    eagerly loaded. An order is included if any of its items is for a ticket
    type belonging to this event.
    """
    stmt = (
        select(Order)
        .join(Order.items)
        .join(OrderItem.ticket_type)
        .where(TicketType.event_id == event_id)
        .options(
            selectinload(Order.user),
            selectinload(Order.items).selectinload(OrderItem.ticket_type),
            selectinload(Order.tickets).selectinload(Ticket.ticket_type),
            selectinload(Order.registration_answers).selectinload(
                RegistrationAnswer.question
            ),
        )
        .order_by(Order.created_at.desc())
        .distinct()
    )
    return db.scalars(stmt).unique().all()


def get_event_recipient_emails(
    db: Session,
    *,
    event_id: int,
    statuses: Sequence[OrderStatus] = (OrderStatus.PAID,),
) -> list[str]:
    """Unique emails of guests with an order (in ``statuses``) for an event."""
    stmt = (
        select(User.email)
        .join(Order, Order.user_id == User.id)
        .join(OrderItem, OrderItem.order_id == Order.id)
        .join(TicketType, TicketType.id == OrderItem.ticket_type_id)
        .where(
            TicketType.event_id == event_id,
            Order.status.in_(statuses),
            User.is_active.is_(True),
        )
        .distinct()
    )
    return list(db.scalars(stmt).all())


def create(db: Session, *, obj_in: OrderCreate, user_id: int) -> Order:
    """Place an order, reserving inventory.

    Locks the requested ticket types, validates availability and per-order
    limits, decrements stock to reserve it, applies any discount code (taking
    one of its uses), and records the purchased lines at the price charged.
    A paid order normally stays PENDING until Stripe confirms payment (see
    :func:`fulfill`); an order that costs nothing is PAID with its tickets
    issued straight away. The whole thing commits as a single transaction;
    any failure rolls back cleanly, leaving inventory and code uses untouched.
    """
    # Aggregate quantities so duplicate lines can't dodge stock/limit checks.
    wanted: dict[int, int] = defaultdict(int)
    for item in obj_in.items:
        wanted[item.ticket_type_id] += item.quantity

    try:
        # Lock the rows (ordered by id to avoid deadlocks) for the duration
        # of the transaction so concurrent orders can't oversell.
        stmt = (
            select(TicketType)
            .where(TicketType.id.in_(wanted))
            .order_by(TicketType.id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        ticket_types = {tt.id: tt for tt in db.scalars(stmt).all()}

        order = Order(user_id=user_id, status=OrderStatus.PENDING)

        _reserve_stock(wanted, ticket_types)

        code = _take_discount_use(db, obj_in.discount_code, ticket_types.values())
        _price_items(order, wanted, ticket_types, code)
        if Decimal("0") < order.total_amount < CARD_MINIMUM:
            raise BelowCardMinimumError(
                "Card payments must be at least £0.30. Adjust your tickets "
                "or remove the discount code."
            )

        _attach_registration_answers(
            db,
            order=order,
            event_ids={tt.event_id for tt in ticket_types.values()},
            answers=obj_in.answers,
        )

        if order.total_amount == 0:
            # Nothing to charge, so skip Stripe and issue the tickets now.
            _issue_tickets(order)
            order.status = OrderStatus.PAID

        db.add(order)
        db.commit()
        db.refresh(order)
        return order
    except Exception:
        db.rollback()
        raise


def _reserve_stock(wanted: dict[int, int], ticket_types: dict[int, TicketType]) -> None:
    """Check each requested line can be sold, then take it out of stock.

    The ticket types must already be locked by the caller.
    """
    for ticket_type_id, quantity in sorted(wanted.items()):
        ticket_type = ticket_types.get(ticket_type_id)
        if ticket_type is None:
            raise TicketTypeNotFoundError(
                f"Ticket type {ticket_type_id} not found."
            )
        if ticket_type.event.status is EventStatus.CANCELLED:
            raise EventNotOnSaleError(
                f"'{ticket_type.event.title}' has been cancelled."
            )
        if quantity > ticket_type.max_per_order:
            raise QuantityExceedsMaxError(
                f"Cannot buy {quantity} of '{ticket_type.name}'; "
                f"max per order is {ticket_type.max_per_order}."
            )
        if quantity > ticket_type.quantity_available:
            raise InsufficientStockError(
                f"Only {ticket_type.quantity_available} of "
                f"'{ticket_type.name}' remain."
            )
        ticket_type.quantity_available -= quantity  # reserve


def _take_discount_use(
    db: Session, code_text: str | None, ticket_types: Iterable[TicketType]
) -> DiscountCode | None:
    """Lock the order's discount code, check it can be used, and take one use.

    Runs after the ticket types are locked (the same order ``release`` uses).
    Raises ``InvalidDiscountCodeError`` with a message for the buyer.
    """
    if not code_text:
        return None
    event_ids = {tt.event_id for tt in ticket_types}
    if len(event_ids) != 1:
        raise InvalidDiscountCodeError(
            "A discount code can only be used with tickets from one event."
        )
    code = discount_crud.check_usable(
        discount_crud.lock_by_code(db, event_id=event_ids.pop(), code=code_text)
    )
    code.uses_count += 1
    return code


def _price_items(
    order: Order,
    wanted: dict[int, int],
    ticket_types: dict[int, TicketType],
    code: DiscountCode | None,
) -> None:
    """Add the order's lines at the price actually charged, after any code."""
    total = Decimal("0.00")
    discount = Decimal("0.00")
    for ticket_type_id, quantity in sorted(wanted.items()):
        price = Decimal(ticket_types[ticket_type_id].price)
        unit_price = (
            price if code is None else discount_crud.discounted_price(code, price)
        )
        total += unit_price * quantity
        discount += (price - unit_price) * quantity
        order.items.append(
            OrderItem(
                ticket_type_id=ticket_type_id,
                quantity=quantity,
                unit_price=unit_price,
            )
        )
    order.total_amount = total
    order.discount_amount = discount
    if code is not None:
        order.discount_code_id = code.id


def _issue_tickets(order: Order) -> None:
    """Create one valid ticket per purchased seat on the order."""
    for item in order.items:
        order.tickets.extend(
            Ticket(
                ticket_type_id=item.ticket_type_id,
                owner_id=order.user_id,
                status=TicketStatus.VALID,
                code=generate_ticket_code(),
            )
            for _ in range(item.quantity)
        )


def _attach_registration_answers(
    db: Session,
    *,
    order: Order,
    event_ids: set[int],
    answers,
) -> None:
    """Validate and attach registration answers to a new order.

    Ensures every required question for the order's event(s) is answered and
    that submitted answers reference questions belonging to those events.
    """
    questions = {
        q.id: q
        for q in db.scalars(
            select(RegistrationQuestion).where(
                RegistrationQuestion.event_id.in_(event_ids)
            )
        ).all()
    }
    provided = {a.question_id: a.value.strip() for a in answers}

    for question_id in provided:
        if question_id not in questions:
            raise InvalidQuestionError(
                f"Question {question_id} does not belong to this event."
            )

    for question in questions.values():
        answer = provided.get(question.id, "")
        if question.required and not answer:
            raise MissingRequiredAnswerError(
                f"'{question.label}' is required."
            )
        if answer:
            order.registration_answers.append(
                RegistrationAnswer(question_id=question.id, value=answer)
            )


def fulfill(
    db: Session, *, order_id: int, payment_intent_id: str | None = None
) -> tuple[Order | None, bool]:
    """Mark a pending order PAID and issue its tickets.

    Idempotent and safe against concurrent webhook deliveries: the order row is
    locked for the transaction, and an order that is already PAID (or was
    CANCELLED) is returned unchanged without issuing duplicate tickets.

    Returns ``(order, newly_paid)``; ``newly_paid`` is True only for the one
    call that moved the order from pending to paid.
    """
    try:
        stmt = (
            select(Order)
            .where(Order.id == order_id)
            .options(selectinload(Order.items))
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        order = db.scalars(stmt).first()
        if order is None:
            return None, False
        if order.status is not OrderStatus.PENDING:
            # Already fulfilled or cancelled — nothing to do (idempotent).
            if order.status is OrderStatus.CANCELLED:
                logger.warning(
                    "Payment completed for cancelled order %s; refund it in Stripe.",
                    order.id,
                )
            return order, False

        _issue_tickets(order)

        cancelled = db.scalars(
            select(Event.id)
            .join(TicketType, TicketType.event_id == Event.id)
            .where(
                TicketType.id.in_([item.ticket_type_id for item in order.items]),
                Event.status == EventStatus.CANCELLED,
            )
        ).all()
        if cancelled:
            # Paid just as its event was cancelled: the host can refund it
            # from the guest list.
            logger.warning(
                "Order %s paid for cancelled event(s) %s; needs a refund.",
                order.id,
                sorted(set(cancelled)),
            )

        order.status = OrderStatus.PAID
        if payment_intent_id:
            order.stripe_payment_intent_id = payment_intent_id
        db.add(order)
        db.commit()
        db.refresh(order)
        return order, True
    except Exception:
        db.rollback()
        raise


def release(db: Session, *, order_id: int) -> Order | None:
    """Cancel a pending order and return its reserved inventory to stock.

    Used when a Checkout Session expires or payment fails. Idempotent: only
    PENDING orders are touched, so a paid or already-cancelled order is left
    alone.
    """
    try:
        stmt = (
            select(Order)
            .where(Order.id == order_id)
            .options(selectinload(Order.items))
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        order = db.scalars(stmt).first()
        if order is None:
            return None
        if order.status is not OrderStatus.PENDING:
            return order

        wanted = {item.ticket_type_id for item in order.items}
        if wanted:
            tt_stmt = (
                select(TicketType)
                .where(TicketType.id.in_(wanted))
                .order_by(TicketType.id)
                .with_for_update()
                .execution_options(populate_existing=True)
            )
            ticket_types = {tt.id: tt for tt in db.scalars(tt_stmt).all()}
            for item in order.items:
                ticket_type = ticket_types.get(item.ticket_type_id)
                if ticket_type is not None:
                    ticket_type.quantity_available += item.quantity

        _give_back_discount_use(db, order)
        order.status = OrderStatus.CANCELLED
        db.add(order)
        db.commit()
        db.refresh(order)
        return order
    except Exception:
        db.rollback()
        raise



def _give_back_discount_use(db: Session, order: Order) -> None:
    """Return the use an unpaid order took from its discount code, if any."""
    if order.discount_code_id is None:
        return
    code = db.scalars(
        select(DiscountCode)
        .where(DiscountCode.id == order.discount_code_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).first()
    if code is not None and code.uses_count > 0:
        code.uses_count -= 1

def status_for_event(order: Order, event_id: int) -> OrderStatus:
    """The order's status as seen from one event: REFUNDED once every one of its
    tickets for that event has been refunded, even while the order stays PAID
    for another event. Needs ``order.tickets`` (and their types) loaded."""
    tickets = _event_tickets(order, event_id)
    if (
        order.refunded_at is not None
        and tickets
        and all(t.status is TicketStatus.CANCELLED for t in tickets)
    ):
        return OrderStatus.REFUNDED
    return order.status


def _lock_for_refund(db: Session, *, order_id: int, event_id: int) -> Order:
    """Lock the order, then its tickets for the event, re-reading both.

    Locking the tickets means a door check-in can't land between the refund's
    checks and its write (check-in locks only the ticket row).
    """
    order = db.scalars(
        select(Order)
        .where(Order.id == order_id)
        .options(
            selectinload(Order.items),
            selectinload(Order.tickets).selectinload(Ticket.ticket_type),
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    ).first()
    if order is None:
        raise OrderNotFoundError("Order not found.")
    db.scalars(
        select(Ticket)
        .join(TicketType, TicketType.id == Ticket.ticket_type_id)
        .where(Ticket.order_id == order.id, TicketType.event_id == event_id)
        .order_by(Ticket.id)
        .with_for_update(of=Ticket)
        .execution_options(populate_existing=True)
    ).all()
    return order


def _refundable_tickets(
    db: Session, *, order: Order, event_id: int, self_service: bool
) -> list[Ticket]:
    """The order's live tickets for the event, or raise why they can't be
    refunded."""
    event_tickets = _event_tickets(order, event_id)
    if not event_tickets:
        raise OrderNotFoundError("Order not found.")
    if order.status is OrderStatus.REFUNDED:
        raise AlreadyRefundedError("This order has already been refunded.")
    if order.status is not OrderStatus.PAID:
        raise OrderNotRefundableError(
            f"Only paid orders can be refunded; this one is {order.status.value}."
        )
    if self_service:
        reason = self_refund_block_reason(order, db.get(Event, event_id))
        if reason:
            raise OrderNotRefundableError(reason)
    live = [t for t in event_tickets if t.status is not TicketStatus.CANCELLED]
    if not live:
        raise AlreadyRefundedError(
            "This order's tickets for the event are already refunded."
        )
    return live


def _apply_refund(
    db: Session, *, order: Order, live: list[Ticket], amount: Decimal
) -> None:
    """Cancel and restock the refunded tickets and record the refund."""
    restock = Counter(t.ticket_type_id for t in live)
    ticket_types = db.scalars(
        select(TicketType)
        .where(TicketType.id.in_(restock))
        .order_by(TicketType.id)
        .with_for_update()
        # Re-read stock under the lock: the ticket types were loaded
        # (unlocked) with the order, before the Stripe call.
        .execution_options(populate_existing=True)
    ).all()
    for ticket_type in ticket_types:
        ticket_type.quantity_available += restock[ticket_type.id]

    for ticket in live:
        ticket.status = TicketStatus.CANCELLED
    order.refunded_amount = Decimal(order.refunded_amount or 0) + amount
    order.refunded_at = datetime.now(timezone.utc)
    if all(t.status is TicketStatus.CANCELLED for t in order.tickets):
        order.status = OrderStatus.REFUNDED


def refund_for_event(
    db: Session, *, order_id: int, event_id: int, self_service: bool = False
) -> RefundResult:
    """Refund every non-cancelled ticket of a paid order for one event.

    Locks the order, its tickets for the event, then its ticket types (ordered
    by id, matching :func:`release`) so concurrent refunds and check-ins
    serialize. Stripe is called before any state changes; if it fails nothing
    is written. The order becomes REFUNDED once it has no live tickets left.
    Callers check who may refund; ``self_service`` applies the buyer's limits
    (:func:`self_refund_block_reason`) under the lock.

    Raises ``OrderNotFoundError``, ``OrderNotRefundableError``,
    ``stripe_service.StripeNotConfiguredError`` or ``stripe.error.StripeError``.
    """
    try:
        order = _lock_for_refund(db, order_id=order_id, event_id=event_id)
        live = _refundable_tickets(
            db, order=order, event_id=event_id, self_service=self_service
        )
        unit_price = {item.ticket_type_id: item.unit_price for item in order.items}
        amount = sum(
            (Decimal(unit_price[t.ticket_type_id]) for t in live), Decimal("0.00")
        )
        if amount > 0:
            if not order.stripe_payment_intent_id:
                raise OrderNotRefundableError(
                    "This order has no Stripe payment to refund."
                )
            stripe_service.create_refund(
                payment_intent_id=order.stripe_payment_intent_id,
                amount=amount,
                idempotency_key=f"refund-order-{order.id}-event-{event_id}",
                metadata={"order_id": str(order.id), "event_id": str(event_id)},
            )
        _apply_refund(db, order=order, live=live, amount=amount)
        db.add(order)
        db.commit()
        db.refresh(order)
        return RefundResult(order=order, event_id=event_id, amount=amount)
    except Exception:
        db.rollback()
        raise


def get_refund_email(db: Session, *, result: RefundResult) -> RefundEmail:
    """Plain data for the refund email after a successful refund. Uses the
    "event cancelled" wording when the event is cancelled."""
    order = result.order
    user = db.get(User, order.user_id)
    event = db.get(Event, result.event_id)
    return RefundEmail(
        order_id=order.id,
        to=user.email,
        buyer_name=user.full_name,
        event_id=result.event_id,
        event_title=event.title,
        amount=result.amount,
        event_cancelled=event.status is EventStatus.CANCELLED,
    )


def get_event_order_ids(
    db: Session, *, event_id: int, status: OrderStatus
) -> list[int]:
    """Ids of orders in ``status`` with any line for the event, oldest first."""
    return list(
        db.scalars(
            select(Order.id)
            .join(OrderItem, OrderItem.order_id == Order.id)
            .join(TicketType, TicketType.id == OrderItem.ticket_type_id)
            .where(TicketType.event_id == event_id, Order.status == status)
            .group_by(Order.id)
            .order_by(Order.id)
        ).all()
    )


def event_has_refunds(db: Session, *, event_id: int) -> bool:
    """Whether any ticket for the event has been refunded (cancelled)."""
    return db.scalar(
        select(
            exists()
            .where(Ticket.ticket_type_id == TicketType.id)
            .where(
                TicketType.event_id == event_id,
                Ticket.status == TicketStatus.CANCELLED,
            )
        )
    )
