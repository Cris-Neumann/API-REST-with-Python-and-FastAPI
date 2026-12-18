"""Dependency providers: the single place where layers are wired together."""

from typing import Annotated

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.models import User
from app.repositories.customer import CustomerRepository
from app.repositories.product import ProductRepository
from app.repositories.user import UserRepository
from app.services.auth import AuthService
from app.services.catalog import CustomerService, ProductService

SessionDep = Annotated[Session, Depends(get_db)]
SettingsDep = Annotated[Settings, Depends(get_settings)]

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{get_settings().api_v1_prefix}/auth/token")


def get_auth_service(session: SessionDep, settings: SettingsDep) -> AuthService:
    return AuthService(UserRepository(session), settings)


def get_customer_service(session: SessionDep) -> CustomerService:
    return CustomerService(CustomerRepository(session))


def get_product_service(session: SessionDep) -> ProductService:
    return ProductService(ProductRepository(session))


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
CustomerServiceDep = Annotated[CustomerService, Depends(get_customer_service)]
ProductServiceDep = Annotated[ProductService, Depends(get_product_service)]


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)], auth_service: AuthServiceDep
) -> User:
    return auth_service.get_user_from_token(token)


CurrentUser = Annotated[User, Depends(get_current_user)]
