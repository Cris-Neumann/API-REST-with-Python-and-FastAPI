"""Password hashing (Argon2 via pwdlib) and JWT access tokens (PyJWT)."""

from datetime import UTC, datetime, timedelta
from functools import lru_cache

import jwt
from pwdlib import PasswordHash

from app.core.config import Settings

TOKEN_TYPE_ACCESS = "access"  # noqa: S105 - token type claim, not a secret

_password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return _password_hash.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    return _password_hash.verify(password, hashed_password)


@lru_cache
def _dummy_hash() -> str:
    return _password_hash.hash("dummy-password-used-to-equalise-timing")


def burn_password_check(password: str) -> None:
    """Spend the same time as a real check so unknown emails are not detectable by timing."""
    _password_hash.verify(password, _dummy_hash())


def create_access_token(
    subject: str, settings: Settings, expires_delta: timedelta | None = None
) -> str:
    now = datetime.now(UTC)
    expires_delta = expires_delta or timedelta(minutes=settings.access_token_expire_minutes)
    payload = {
        "sub": subject,
        "type": TOKEN_TYPE_ACCESS,
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "iat": now,
        "nbf": now,
        "exp": now + expires_delta,
    }
    return jwt.encode(
        payload, settings.jwt_secret_key.get_secret_value(), algorithm=settings.jwt_algorithm
    )


def decode_access_token(token: str, settings: Settings) -> str:
    """Return the token subject. Raises ``jwt.InvalidTokenError`` for any invalid token."""
    payload = jwt.decode(
        token,
        settings.jwt_secret_key.get_secret_value(),
        algorithms=[settings.jwt_algorithm],
        audience=settings.jwt_audience,
        issuer=settings.jwt_issuer,
        options={"require": ["sub", "type", "iss", "aud", "iat", "exp"]},
    )
    if payload["type"] != TOKEN_TYPE_ACCESS:
        raise jwt.InvalidTokenError("Unexpected token type")
    return str(payload["sub"])
