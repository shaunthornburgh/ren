import logging
from typing import Annotated

import stripe
from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    HTTPException,
    Query,
    status,
)
from sqlalchemy.orm import Session

from app import crud
from app.core import email
from app.core import stripe as stripe_service
from app.crud.discount_code import InvalidDiscountCodeError
from app.crud.order import (
    BelowCardMinimumError,
    EventNotOnSaleError,
    InsufficientStockError,
    InvalidQuestionError,
    MissingRequiredAnswerError,
    OrderNotFoundError,
    OrderNotRefundableError,
    QuantityExceedsMaxError,
    TicketTypeNotFoundError,
)
from app.api.v1.waitlist import notify_waitlist
from app.deps import get_current_active_user, get_db
from app.models.order import Order, OrderStatus
from app.models.user import User
from app.schemas.order import (
    OrderCreate,
    OrderEventRead,
    OrderRead,
    RefundRead,
    RefundRequest,
)

logger = logging.getLogger(__name__)

router = APIRouter(tags=["orders"])


def refund_order_for_event(
    db: Session,
    background_tasks: BackgroundTasks,
    *,
    order_id: int,
    event_id: int,
    self_service: bool = False,
) -> RefundRead:
    """Refund an order's tickets for one event and queue the buyer's email.

    Shared by the host and attendee refund routes, which check who may refund
    before calling this. Maps refund failures to HTTP errors.
    """
    try:
        result = crud.order.refund_for_event(
            db, order_id=order_id, event_id=event_id, self_service=self_service
        )
    except OrderNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Order not found."
        )
    except OrderNotRefundableError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except stripe_service.StripeNotConfiguredError:
        logger.exception("Stripe is not configured")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Refunds are not currently available.",
        )
    except stripe.error.StripeError as exc:
        logger.error(
            "Stripe refund failed for order %s: %s", order_id, type(exc).__name__
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Could not process the refund. Please try again.",
        )

    background_tasks.add_task(
        email.send_refund_email, crud.order.get_refund_email(db, result=result)
    )
    notify_waitlist(
        db, background_tasks, [item.ticket_type_id for item in result.order.items]
    )
    return RefundRead(
        order_id=result.order.id,
        event_id=event_id,
        amount_refunded=result.amount,
        order_status=result.order.status,
    )


@router.post(
    "/orders",
    response_model=OrderRead,
    status_code=status.HTTP_201_CREATED,
)
def create_order(
    order_in: OrderCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    background_tasks: BackgroundTasks,
) -> Order:
    """Start a purchase: reserve inventory and create the order.

    A PENDING order is paid next through
    ``POST /payments/orders/{order_id}/checkout-session``. An order that costs
    nothing comes back PAID with its tickets, and its confirmation email is
    sent, as the Stripe webhook does for paid orders.
    """
    try:
        order = crud.order.create(db, obj_in=order_in, user_id=current_user.id)
    except TicketTypeNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        )
    except (
        QuantityExceedsMaxError,
        MissingRequiredAnswerError,
        InvalidQuestionError,
        InvalidDiscountCodeError,
        BelowCardMinimumError,
    ) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        )
    except (InsufficientStockError, EventNotOnSaleError) as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        )

    if order.status is OrderStatus.PAID:
        confirmation = crud.order.get_confirmation_email(db, order_id=order.id)
        if confirmation is not None:
            background_tasks.add_task(email.send_order_confirmation, confirmation)
    return order


@router.get("/my-orders", response_model=list[OrderRead])
def list_my_orders(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
) -> list[OrderRead]:
    """List the authenticated user's orders, newest first. Signed-in user.

    Each order lists the events it has tickets for and whether the buyer can
    refund it for that event themselves.
    """
    orders = crud.order.get_multi_by_user(
        db, user_id=current_user.id, skip=skip, limit=limit
    )
    result: list[OrderRead] = []
    for order in orders:
        events = {item.ticket_type.event_id: item.ticket_type.event for item in order.items}
        read = OrderRead.model_validate(order)
        read.events = [
            OrderEventRead(
                event_id=event.id,
                title=event.title,
                start_datetime=event.start_datetime,
                can_refund=crud.order.self_refund_block_reason(order, event) is None,
            )
            for event in sorted(events.values(), key=lambda e: e.start_datetime)
        ]
        result.append(read)
    return result


@router.post("/orders/{order_id}/refund", response_model=RefundRead)
def refund_my_order(
    order_id: int,
    refund_in: RefundRequest,
    db: Annotated[Session, Depends(get_db)],
    background_tasks: BackgroundTasks,
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> RefundRead:
    """Refund the caller's own order for one event, before it starts. Buyer only."""
    order = db.get(Order, order_id)
    if order is None or order.user_id != current_user.id:
        # Don't leak the existence of other users' orders.
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Order not found."
        )
    return refund_order_for_event(
        db,
        background_tasks,
        order_id=order_id,
        event_id=refund_in.event_id,
        self_service=True,
    )
