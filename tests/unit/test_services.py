"""Service tests with in-memory fake repositories: no database, no HTTP."""

from collections.abc import Sequence

import pytest

from app.core.config import get_settings
from app.core.exceptions import AuthenticationError, NotFoundError
from app.core.security import create_access_token, hash_password
from app.models import Customer, User
from app.schemas.customer import CustomerQuery
from app.services.auth import INVALID_CREDENTIALS, AuthService
from app.services.catalog import CustomerService

SETTINGS = get_settings()
PASSWORD = "a-valid-password"


class FakeUserRepository:
    def __init__(self, *users: User) -> None:
        self._users = {user.id: user for user in users}

    def get(self, user_id: int) -> User | None:
        return self._users.get(user_id)

    def get_by_email(self, email: str) -> User | None:
        return next((u for u in self._users.values() if u.email == email), None)


class FakeCustomerRepository:
    def __init__(self, *customers: Customer) -> None:
        self._customers = list(customers)

    def get(self, customer_id: int) -> Customer | None:
        return next((c for c in self._customers if c.id == customer_id), None)

    def list(
        self, *, country: str | None, limit: int, offset: int
    ) -> tuple[Sequence[Customer], int]:
        rows = [c for c in self._customers if country is None or c.country == country]
        return rows[offset : offset + limit], len(rows)


def make_user(user_id: int = 1, *, active: bool = True) -> User:
    return User(
        id=user_id,
        email=f"u{user_id}@example.com",
        hashed_password=hash_password(PASSWORD),
        is_active=active,
        is_superuser=False,
    )


def make_customer(customer_id: int, country: str = "Chile") -> Customer:
    return Customer(
        id=customer_id,
        national_id=str(customer_id),
        first_name="A",
        last_name="B",
        age=30,
        country=country,
        monthly_income=1,
    )


def auth_service(*users: User) -> AuthService:
    return AuthService(FakeUserRepository(*users), SETTINGS)  # type: ignore[arg-type]


class TestAuthService:
    def test_login_returns_bearer_token(self) -> None:
        token = auth_service(make_user()).login("u1@example.com", PASSWORD)
        assert token.token_type == "bearer"
        assert token.expires_in == SETTINGS.access_token_expire_minutes * 60

    @pytest.mark.parametrize(
        ("email", "password", "active"),
        [
            ("u1@example.com", "wrong-password", True),
            ("nobody@example.com", PASSWORD, True),
            ("u1@example.com", PASSWORD, False),
        ],
        ids=["wrong-password", "unknown-email", "inactive-user"],
    )
    def test_login_failures_are_indistinguishable(
        self, email: str, password: str, active: bool
    ) -> None:
        with pytest.raises(AuthenticationError) as exc_info:
            auth_service(make_user(active=active)).login(email, password)
        assert exc_info.value.detail == INVALID_CREDENTIALS

    def test_token_resolves_to_user(self) -> None:
        user = make_user()
        token = create_access_token("1", SETTINGS)
        assert auth_service(user).get_user_from_token(token) is user

    @pytest.mark.parametrize(
        "subject", ["999", "not-an-int"], ids=["deleted-user", "malformed-subject"]
    )
    def test_token_for_missing_user_is_rejected(self, subject: str) -> None:
        with pytest.raises(AuthenticationError):
            auth_service(make_user()).get_user_from_token(create_access_token(subject, SETTINGS))

    def test_token_of_user_deactivated_after_issue_is_rejected(self) -> None:
        token = create_access_token("1", SETTINGS)
        with pytest.raises(AuthenticationError):
            auth_service(make_user(active=False)).get_user_from_token(token)


class TestCustomerService:
    def test_get_missing_customer_raises_not_found(self) -> None:
        service = CustomerService(FakeCustomerRepository())  # type: ignore[arg-type]
        with pytest.raises(NotFoundError):
            service.get(1)

    def test_list_builds_page(self) -> None:
        repo = FakeCustomerRepository(make_customer(1), make_customer(2, "Perú"), make_customer(3))
        page = CustomerService(repo).list(CustomerQuery(country="Chile", limit=1))  # type: ignore[arg-type]
        assert page.total == 2
        assert [c.id for c in page.items] == [1]
        assert (page.limit, page.offset) == (1, 0)
