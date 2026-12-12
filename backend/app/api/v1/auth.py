from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app import crud
from app.core import email
from app.core.config import settings
from app.core.security import (
    PASSWORD_RESET_TOKEN_MINUTES,
    create_access_token,
    create_password_reset_token,
    verify_password_reset_token,
)
from app.deps import get_current_active_user, get_db
from app.models.user import User
from app.schemas.token import Token
from app.schemas.user import (
    ForgotPasswordRequest,
    MessageRead,
    ResetPasswordRequest,
    UserCreate,
    UserLogin,
    UserRead,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def _token_for(user: User) -> Token:
    """Build an access token embedding the user's role."""
    access_token = create_access_token(
        subject=user.id, extra_claims={"role": user.role.value}
    )
    return Token(access_token=access_token)


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
)
def register(
    user_in: UserCreate,
    db: Annotated[Session, Depends(get_db)],
) -> User:
    """Register a new customer account with its personal calendar.

    The user and calendar are committed together: if either insert fails,
    neither is persisted.
    """
    if crud.user.get_by_email(db, email=user_in.email) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email already exists.",
        )
    try:
        user = crud.user.create(db, obj_in=user_in, commit=False)
        crud.calendar.create_personal(db, user=user)
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(user)
    # Link any host invites that were waiting on this email.
    crud.event_host.link_pending_for_user(db, user=user)
    return user


@router.post("/login", response_model=Token)
def login(
    credentials: UserLogin,
    db: Annotated[Session, Depends(get_db)],
) -> Token:
    """Authenticate with email + password and return a bearer token."""
    user = crud.user.authenticate(
        db, email=credentials.email, password=credentials.password
    )
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account is inactive.",
        )
    # Link any host invites that were waiting on this email.
    crud.event_host.link_pending_for_user(db, user=user)
    return _token_for(user)


@router.post("/token", response_model=Token, include_in_schema=False)
def login_form(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: Annotated[Session, Depends(get_db)],
) -> Token:
    """OAuth2 password-flow endpoint backing Swagger's Authorize button.

    Uses the standard form fields (`username` = email, `password`).
    """
    user = crud.user.authenticate(
        db, email=form_data.username, password=form_data.password
    )
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return _token_for(user)


_FORGOT_REPLY = (
    "If an account exists for that email, we've sent a link to reset your password."
)
_INVALID_RESET = "This reset link is invalid or has expired."


@router.post(
    "/forgot-password",
    response_model=MessageRead,
    status_code=status.HTTP_202_ACCEPTED,
)
def forgot_password(
    body: ForgotPasswordRequest,
    db: Annotated[Session, Depends(get_db)],
    background_tasks: BackgroundTasks,
) -> MessageRead:
    """Email a password reset link. Public.

    Always gives the same reply, whether or not the account exists, is active,
    or was sent a link within the cooldown, so it can't reveal accounts.
    """
    user = crud.user.get_by_email(db, email=body.email)
    if user is not None and crud.user.claim_reset_email_slot(db, user_id=user.id):
        token = create_password_reset_token(
            user_id=user.id, hashed_password=user.hashed_password
        )
        background_tasks.add_task(
            email.send_password_reset_email,
            email.PasswordResetEmail(
                to=user.email,
                name=user.full_name,
                reset_url=f"{settings.FRONTEND_URL}/reset-password?token={token}",
                expires_minutes=PASSWORD_RESET_TOKEN_MINUTES,
            ),
        )
    return MessageRead(detail=_FORGOT_REPLY)


@router.post("/reset-password", response_model=MessageRead)
def reset_password(
    body: ResetPasswordRequest,
    db: Annotated[Session, Depends(get_db)],
) -> MessageRead:
    """Set a new password from a reset link. Public; signs out every session."""
    claims = verify_password_reset_token(body.token)
    if claims is None or not crud.user.reset_password(
        db, user_id=claims[0], fingerprint=claims[1], new_password=body.password
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=_INVALID_RESET
        )
    return MessageRead(detail="Your password has been updated. Please sign in.")


@router.get("/me", response_model=UserRead)
def read_me(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> User:
    """Return the currently authenticated, active user."""
    return current_user
