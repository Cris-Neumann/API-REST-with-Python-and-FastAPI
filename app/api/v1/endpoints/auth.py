from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import AuthServiceDep, CurrentUser
from app.api.errors import COMMON_ERROR_RESPONSES
from app.models import User
from app.schemas.auth import Token, UserRead

router = APIRouter(prefix="/auth", tags=["auth"], responses=COMMON_ERROR_RESPONSES)


@router.post("/token", summary="Obtain an access token (OAuth2 password flow)")
def login_for_access_token(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    auth_service: AuthServiceDep,
) -> Token:
    """The OAuth2 ``username`` field carries the user's email."""
    return auth_service.login(form_data.username, form_data.password)


@router.get("/me", response_model=UserRead, summary="Current authenticated user")
def read_current_user(current_user: CurrentUser) -> User:
    return current_user
