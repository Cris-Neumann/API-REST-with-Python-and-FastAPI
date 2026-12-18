---
name: api-security
description: Authentication, authorization, JWT, password hashing, secrets and secure error handling in this API. Use when touching login, tokens, protected routes, user data, configuration secrets, CORS, or when reviewing a change for security issues.
---

# API security

The non-negotiable rules are in `CLAUDE.md`. This skill explains how the pieces work and how to
change them safely.

## How authentication works today

- `POST /api/v1/auth/token` (`app/api/v1/endpoints/auth.py`) → `AuthService.login`.
- Unknown email → `burn_password_check()` so response time does not reveal which emails exist.
  Wrong password, unknown email and inactive user return the **same** 401 message.
- Token (`app/core/security.py`): PyJWT HS256 with `sub` (user id as string), `type="access"`,
  `iss`, `aud`, `iat`, `nbf`, `exp` (15 min default).
- `decode_access_token` pins the algorithm list, requires all claims and checks `type`.
  `alg=none`, a foreign key, a wrong audience or an expired token all fail (tests in
  `tests/unit/test_security.py`).
- `get_current_user` (`app/api/deps.py`) reloads the user on every request and rejects missing or
  inactive users with 401 + `WWW-Authenticate: Bearer`.

## Procedures

**Protect a new router:** `APIRouter(..., dependencies=[Depends(get_current_user)])`; if the
handler needs the user, take `current_user: CurrentUser` instead. Add the route to
`test_protected_routes_require_a_token`.

**Restrict to superusers (when write endpoints exist):** add in `deps.py`
```python
def require_superuser(user: CurrentUser) -> User:
    if not user.is_superuser:
        raise ForbiddenError()  # new AppError subclass with status_code = 403
    return user
```
Do not add it before a route uses it.

**Store a password:** only `hash_password()`. To change the algorithm, pwdlib's
`verify_and_update` lets you rehash on next login. Never log passwords, tokens or hashes.

**Add a secret/config value:** field in `Settings` (`SecretStr` for secrets, no default for
required ones), document it in `.env.example` with a placeholder, read it via `get_settings()`.

**Rotate `JWT_SECRET_KEY`:** change the env var and restart; every issued token becomes invalid
(acceptable with 15-minute tokens). Generate with `python -c "import secrets; print(secrets.token_hex(32))"`.
The key hardcoded in the original repository is public in git history: never reuse it.

**CORS:** `CORS_ORIGINS` JSON list; empty = no CORS middleware. Never `["*"]` with credentials.

## Review checklist

- [ ] No route serving data without `get_current_user`.
- [ ] Response schemas exclude `hashed_password` and other internals.
- [ ] Errors raise domain exceptions; nothing echoes stack traces, SQL or driver messages
      (the 503/500 handlers already hide them — do not bypass them).
- [ ] Inputs constrained (lengths, ranges, `extra="forbid"` on query models).
- [ ] SQL only through SQLAlchemy constructs/bound parameters; `text()` only with `:params`.
- [ ] New config secrets come from the environment, with no usable default.
- [ ] Login-related changes keep failure responses indistinguishable.

## Not implemented yet (Hito 5)

Refresh tokens, token revocation, rate limiting on `/auth/token`, RBAC on write endpoints.
Do not describe them as existing.
