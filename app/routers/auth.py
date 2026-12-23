"""Rutas de login: obtener un token y consultar el usuario logueado."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select

from app.database import DbSession
from app.models import User
from app.schemas import Token, UserOut
from app.security import CurrentUser, create_access_token, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/token")
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbSession) -> Token:
    """Login con email (campo `username`) y contraseña. Devuelve un token JWT."""
    user = db.scalar(select(User).where(User.email == form.username))

    # Mismo mensaje en los tres casos para no revelar qué emails existen.
    if (
        user is None
        or not verify_password(form.password, user.hashed_password)
        or not user.is_active
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return Token(access_token=create_access_token(user.id))


@router.get("/me", response_model=UserOut)
def read_me(user: CurrentUser) -> User:
    """Datos del usuario dueño del token."""
    return user
