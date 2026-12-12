from collections.abc import Sequence
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session

from app.core.security import (
    fingerprint_matches,
    hash_password,
    verify_password,
)
from app.models.user import User, UserRole
from app.schemas.user import AdminUserUpdate, UserCreate, UserProfileUpdate


def get(db: Session, *, id: int) -> User | None:
    """Fetch a user by primary key."""
    return db.get(User, id)


def get_by_email(db: Session, *, email: str) -> User | None:
    """Fetch a user by email (case-sensitive as stored)."""
    return db.scalar(select(User).where(User.email == email))


def create(
    db: Session,
    *,
    obj_in: UserCreate,
    role: UserRole = UserRole.CUSTOMER,
    commit: bool = True,
) -> User:
    """Persist a new user with a hashed password.

    With ``commit=False`` the row is only flushed (so ``id`` is set) and the
    caller owns the transaction.
    """
    user = User(
        email=obj_in.email,
        full_name=obj_in.full_name,
        hashed_password=hash_password(obj_in.password),
        role=role,
    )
    db.add(user)
    if not commit:
        db.flush()
        return user
    db.commit()
    db.refresh(user)
    return user


def update_profile(
    db: Session, *, db_obj: User, obj_in: UserProfileUpdate
) -> User:
    """Apply a partial update to a user's public profile fields."""
    data = obj_in.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(db_obj, field, value)
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj


def display_name_for(user: User) -> str:
    """Resolve a public display name without exposing the raw email."""
    return (
        user.display_name
        or user.full_name
        or user.email.split("@")[0]
    )


def authenticate(db: Session, *, email: str, password: str) -> User | None:
    """Return the user if the email exists and the password matches, else None."""
    user = get_by_email(db, email=email)
    if user is None or not verify_password(password, user.hashed_password):
        return None
    return user


def get_multi_for_admin(
    db: Session,
    *,
    q: str | None = None,
    role: UserRole | None = None,
    skip: int = 0,
    limit: int = 50,
) -> Sequence[User]:
    """List users newest first, optionally searched by name/email and role."""
    stmt = select(User)
    if q:
        pattern = f"%{q}%"
        stmt = stmt.where(
            or_(
                User.email.ilike(pattern),
                User.full_name.ilike(pattern),
                User.display_name.ilike(pattern),
            )
        )
    if role is not None:
        stmt = stmt.where(User.role == role)
    stmt = (
        stmt.order_by(User.created_at.desc(), User.id.desc())
        .offset(skip)
        .limit(limit)
    )
    return db.scalars(stmt).all()


def admin_update(db: Session, *, db_obj: User, obj_in: AdminUserUpdate) -> User:
    """Apply an admin's partial update to a user's role / active flag."""
    data = obj_in.model_dump(exclude_unset=True, exclude_none=True)
    for field, value in data.items():
        setattr(db_obj, field, value)
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj


# At most one reset email per account in this window.
RESET_EMAIL_COOLDOWN = timedelta(minutes=5)


def claim_reset_email_slot(db: Session, *, user_id: int) -> bool:
    """Atomically record a reset email for an active user, unless one was sent
    within the cooldown. True means the caller should send it."""
    claimed = db.scalar(
        update(User)
        .where(
            User.id == user_id,
            User.is_active.is_(True),
            or_(
                User.password_reset_sent_at.is_(None),
                User.password_reset_sent_at < func.now() - RESET_EMAIL_COOLDOWN,
            ),
        )
        .values(password_reset_sent_at=func.now())
        .returning(User.id)
    )
    db.commit()
    return claimed is not None


def reset_password(
    db: Session, *, user_id: int, fingerprint: str, new_password: str
) -> bool:
    """Set a new password if the reset token still matches the user.

    Locks the user row and re-checks the fingerprint under the lock, so only
    one of two concurrent resets with the same token wins. Stamps
    ``password_changed_at``, which signs out existing sessions.
    """
    try:
        user = db.scalars(
            select(User)
            .where(User.id == user_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        ).first()
        if (
            user is None
            or not user.is_active
            or not fingerprint_matches(fingerprint, user.hashed_password)
        ):
            db.rollback()
            return False
        user.hashed_password = hash_password(new_password)
        user.password_changed_at = datetime.now(timezone.utc)
        user.password_reset_sent_at = None
        db.commit()
        return True
    except Exception:
        db.rollback()
        raise
