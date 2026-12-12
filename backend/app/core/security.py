import hashlib
import hmac
from datetime import datetime, timedelta, timezone
from typing import Any

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Hash a plaintext password for storage."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against its stored hash."""
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(
    subject: str | Any,
    expires_delta: timedelta | None = None,
    extra_claims: dict[str, Any] | None = None,
) -> str:
    """Create a signed JWT access token.

    `subject` is stored in the `sub` claim (typically the user id).
    `extra_claims` lets callers embed additional data such as the role.
    """
    now = datetime.now(timezone.utc)
    expire = now + (
        expires_delta
        or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode: dict[str, Any] = {
        "sub": str(subject),
        "exp": expire,
        "iat": now,
    }
    if extra_claims:
        to_encode.update(extra_claims)
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any] | None:
    """Decode and validate a JWT. Returns the payload, or None if invalid."""
    try:
        return jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
    except JWTError:
        return None


# Password reset links: valid for an hour, and single-use because the token
# carries a fingerprint of the password hash it was issued against. Signed with
# a key derived from SECRET_KEY so a reset token can never pass as a login token
# (or the reverse).
PASSWORD_RESET_TOKEN_MINUTES = 60
_RESET_PURPOSE = "password_reset"


def _reset_key() -> str:
    return f"{settings.SECRET_KEY}:password-reset"


def password_fingerprint(hashed_password: str) -> str:
    """A short, non-reversible marker of the current password hash."""
    return hashlib.sha256(hashed_password.encode()).hexdigest()[:16]


def create_password_reset_token(*, user_id: int, hashed_password: str) -> str:
    """A signed reset token for one user, tied to their current password."""
    now = datetime.now(timezone.utc)
    claims = {
        "sub": str(user_id),
        "purpose": _RESET_PURPOSE,
        "pwd": password_fingerprint(hashed_password),
        "iat": now,
        "exp": now + timedelta(minutes=PASSWORD_RESET_TOKEN_MINUTES),
    }
    return jwt.encode(claims, _reset_key(), algorithm=settings.ALGORITHM)


def verify_password_reset_token(token: str) -> tuple[int, str] | None:
    """``(user_id, fingerprint)`` from a valid, unexpired reset token, else
    None. The caller still checks the fingerprint against the user."""
    try:
        payload = jwt.decode(token, _reset_key(), algorithms=[settings.ALGORITHM])
    except JWTError:
        return None
    if payload.get("purpose") != _RESET_PURPOSE:
        return None
    fingerprint = payload.get("pwd")
    try:
        user_id = int(payload.get("sub"))
    except (TypeError, ValueError):
        return None
    if not isinstance(fingerprint, str):
        return None
    return user_id, fingerprint


def fingerprint_matches(fingerprint: str, hashed_password: str) -> bool:
    """Constant-time check that a token was issued for this password hash."""
    return hmac.compare_digest(fingerprint, password_fingerprint(hashed_password))
