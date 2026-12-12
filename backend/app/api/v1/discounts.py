from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app import crud
from app.crud.discount_code import (
    CodeInUseError,
    DiscountCodeError,
    DuplicateCodeError,
    InvalidDiscountCodeError,
)
from app.deps import get_current_active_user, get_db, load_manageable_event
from app.models.discount_code import DiscountCode
from app.models.user import User
from app.schemas.discount_code import (
    DiscountCheckRead,
    DiscountCheckRequest,
    DiscountCodeCreate,
    DiscountCodeRead,
    DiscountCodeUpdate,
)

router = APIRouter(prefix="/events", tags=["discount-codes"])


def _get_code_or_404(db: Session, event_id: int, code_id: int) -> DiscountCode:
    code = crud.discount_code.get_for_event(db, event_id=event_id, id=code_id)
    if code is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Discount code not found.",
        )
    return code


@router.get("/{event_id}/discount-codes", response_model=list[DiscountCodeRead])
def list_discount_codes(
    event_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> list[DiscountCode]:
    """List an event's discount codes, newest first. Event managers only."""
    load_manageable_event(event_id, db, current_user)
    return list(crud.discount_code.get_multi_by_event(db, event_id=event_id))


@router.post(
    "/{event_id}/discount-codes",
    response_model=DiscountCodeRead,
    status_code=status.HTTP_201_CREATED,
)
def create_discount_code(
    event_id: int,
    code_in: DiscountCodeCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> DiscountCode:
    """Create a discount code for an event. Event managers only."""
    load_manageable_event(event_id, db, current_user)
    try:
        return crud.discount_code.create(db, obj_in=code_in, event_id=event_id)
    except DuplicateCodeError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    except DiscountCodeError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.patch(
    "/{event_id}/discount-codes/{code_id}", response_model=DiscountCodeRead
)
def update_discount_code(
    event_id: int,
    code_id: int,
    code_in: DiscountCodeUpdate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> DiscountCode:
    """Change a code's max uses, expiry or on/off switch. Event managers only."""
    load_manageable_event(event_id, db, current_user)
    code = _get_code_or_404(db, event_id, code_id)
    try:
        return crud.discount_code.update(db, db_obj=code, obj_in=code_in)
    except DiscountCodeError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.delete(
    "/{event_id}/discount-codes/{code_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_discount_code(
    event_id: int,
    code_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Response:
    """Delete a code that has never been used. Event managers only."""
    load_manageable_event(event_id, db, current_user)
    code = _get_code_or_404(db, event_id, code_id)
    try:
        crud.discount_code.delete(db, db_obj=code)
    except CodeInUseError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{event_id}/discount-codes/check", response_model=DiscountCheckRead
)
def check_discount_code(
    event_id: int,
    check_in: DiscountCheckRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> DiscountCheckRead:
    """Tell a signed-in buyer whether a code works for this event right now.

    Only a preview: the order re-checks the code when it's placed.
    """
    if crud.event.get(db, id=event_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Event not found."
        )
    try:
        code = crud.discount_code.check_usable(
            crud.discount_code.get_by_code(db, event_id=event_id, code=check_in.code)
        )
    except InvalidDiscountCodeError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    return DiscountCheckRead(code=code.code, kind=code.kind, amount=code.amount)
