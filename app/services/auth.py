"""Authentication use cases."""

import logging

import jwt

from app.core.config import Settings
from app.core.exceptions import AuthenticationError
from app.core.security import (
    burn_password_check,
    create_access_token,
    decode_access_token,
    verify_password,
)
from app.models import User
from app.repositories.user import UserRepository
from app.schemas.auth import Token

logger = logging.getLogger(__name__)

INVALID_CREDENTIALS = "Incorrect email or password"


class AuthService:
    def __init__(self, repository: UserRepository, settings: Settings) -> None:
        self._repository = repository
        self._settings = settings

    def login(self, email: str, password: str) -> Token:
        user = self._repository.get_by_email(email)
        if user is None:
            burn_password_check(password)
            logger.info("Login failed: unknown email")
            raise AuthenticationError(INVALID_CREDENTIALS)
        if not verify_password(password, user.hashed_password):
            logger.info("Login failed: wrong password for user_id=%s", user.id)
            raise AuthenticationError(INVALID_CREDENTIALS)
        if not user.is_active:
            # Same message as a wrong password: do not reveal account state.
            logger.info("Login rejected: inactive user_id=%s", user.id)
            raise AuthenticationError(INVALID_CREDENTIALS)

        token = create_access_token(str(user.id), self._settings)
        return Token(access_token=token, expires_in=self._settings.access_token_expire_minutes * 60)

    def get_user_from_token(self, token: str) -> User:
        """Resolve an access token to an active user, re-checked on every request."""
        try:
            subject = decode_access_token(token, self._settings)
            user_id = int(subject)
        except (jwt.InvalidTokenError, ValueError) as exc:
            raise AuthenticationError() from exc
        user = self._repository.get(user_id)
        if user is None or not user.is_active:
            raise AuthenticationError()
        return user
