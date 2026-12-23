"""Seguridad: contraseñas con hash (Argon2) y tokens JWT.

Cómo funciona el login, como la pulsera de un festival:
1. El usuario envía email y contraseña a POST /api/v1/auth/token.
2. Si son correctos, recibe un token firmado que caduca en 15 minutos.
3. En cada petición envía la cabecera `Authorization: Bearer <token>`.
4. `get_current_user` comprueba la firma, la caducidad y que el usuario siga activo.
"""

from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from pwdlib import PasswordHash

from app.config import settings
from app.database import DbSession
from app.models import User

ALGORITHM = "HS256"
password_hash = PasswordHash.recommended()  # Argon2

# Le dice a FastAPI (y al botón "Authorize" de /docs) dónde se obtiene el token.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    return password_hash.verify(password, hashed)


def create_access_token(user_id: int, expires_minutes: int | None = None) -> str:
    minutes = (
        expires_minutes if expires_minutes is not None else settings.access_token_expire_minutes
    )
    payload = {
        "sub": str(user_id),  # "subject": a quién pertenece el token
        "exp": datetime.now(UTC) + timedelta(minutes=minutes),  # caducidad
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=ALGORITHM)


def get_current_user(token: Annotated[str, Depends(oauth2_scheme)], db: DbSession) -> User:
    """Dependencia que protege las rutas: devuelve el usuario del token o responde 401."""
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[ALGORITHM])
        user_id = int(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise unauthorized from None

    user = db.get(User, user_id)
    if user is None or not user.is_active:  # usuario borrado o desactivado
        raise unauthorized
    return user


# Atajo para pedir el usuario logueado en una ruta: `def ruta(user: CurrentUser)`.
CurrentUser = Annotated[User, Depends(get_current_user)]
