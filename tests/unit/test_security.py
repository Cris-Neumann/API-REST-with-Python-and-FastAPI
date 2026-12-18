from datetime import timedelta

import jwt
import pytest
from pydantic import SecretStr

from app.core.config import get_settings
from app.core.security import (
    burn_password_check,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)

SETTINGS = get_settings()


def test_hash_is_salted_and_verifiable() -> None:
    first, second = hash_password("s3cret-password"), hash_password("s3cret-password")
    assert first != second
    assert first.startswith("$argon2")
    assert verify_password("s3cret-password", first)
    assert not verify_password("wrong-password", first)


def test_burn_password_check_does_not_raise() -> None:
    burn_password_check("anything")


def test_access_token_round_trip() -> None:
    token = create_access_token("42", SETTINGS)
    assert decode_access_token(token, SETTINGS) == "42"


def test_token_contains_standard_claims() -> None:
    claims = jwt.decode(
        create_access_token("1", SETTINGS),
        options={"verify_signature": False},
    )
    assert {"sub", "type", "iss", "aud", "iat", "nbf", "exp"} <= claims.keys()


def test_expired_token_is_rejected() -> None:
    token = create_access_token("1", SETTINGS, expires_delta=timedelta(seconds=-1))
    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(token, SETTINGS)


def test_token_signed_with_another_key_is_rejected() -> None:
    other = SETTINGS.model_copy(update={"jwt_secret_key": SecretStr("x" * 64)})
    with pytest.raises(jwt.InvalidSignatureError):
        decode_access_token(create_access_token("1", other), SETTINGS)


def test_wrong_audience_is_rejected() -> None:
    other = SETTINGS.model_copy(update={"jwt_audience": "another-api"})
    with pytest.raises(jwt.InvalidAudienceError):
        decode_access_token(create_access_token("1", other), SETTINGS)


def test_non_access_token_type_is_rejected() -> None:
    token = jwt.encode(
        {
            "sub": "1",
            "type": "refresh",
            "iss": SETTINGS.jwt_issuer,
            "aud": SETTINGS.jwt_audience,
            "iat": 0,
            "exp": 9_999_999_999,
        },
        SETTINGS.jwt_secret_key.get_secret_value(),
        algorithm=SETTINGS.jwt_algorithm,
    )
    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(token, SETTINGS)


def test_unsigned_alg_none_token_is_rejected() -> None:
    token = jwt.encode(
        {
            "sub": "1",
            "type": "access",
            "iss": SETTINGS.jwt_issuer,
            "aud": SETTINGS.jwt_audience,
            "iat": 0,
            "exp": 9_999_999_999,
        },
        key=None,
        algorithm="none",
    )
    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(token, SETTINGS)
