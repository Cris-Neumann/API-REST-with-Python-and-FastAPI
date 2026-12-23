---
name: api-security
description: Login JWT, protección de rutas, hash de contraseñas, secretos y revisión de seguridad en esta API. Usar al tocar el login, los tokens, rutas protegidas, datos de usuarios o la configuración secreta, o al revisar un cambio buscando problemas de seguridad.
---

# Seguridad de la API

Reglas obligatorias en `CLAUDE.md`. Todo el código de seguridad está en `app/security.py`
y `app/routers/auth.py`.

## Cómo funciona

- `POST /api/v1/auth/token` busca el usuario por email y verifica el hash (Argon2). Clave mala,
  email desconocido o usuario inactivo → el mismo 401.
- `create_access_token(user_id)` firma `{sub, exp}` con `JWT_SECRET_KEY` (HS256, 15 min).
- `get_current_user` decodifica fijando `algorithms=["HS256"]` (así se rechaza `alg=none`),
  comprueba la caducidad y vuelve a cargar el usuario: si se borró o desactivó → 401.

## Procedimientos

**Proteger un router:** `APIRouter(..., dependencies=[Depends(get_current_user)])`. Si la
función necesita el usuario, recibir `user: CurrentUser`. Añadir la URL a
`test_routes_require_token`.

**Restringir a administradores (cuando haya escrituras):**
```python
def require_superuser(user: CurrentUser) -> User:
    if not user.is_superuser:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    return user
```
No añadirlo hasta que una ruta lo use.

**Guardar una contraseña:** solo `hash_password()`. Nunca escribir contraseñas, tokens ni
hashes en los logs.

**Nuevo valor secreto:** campo en `app/config.py` sin valor por defecto y una línea de ejemplo
en `.env.example`.

**Cambiar `JWT_SECRET_KEY`:** cambiarla en `.env` y reiniciar; los tokens anteriores dejan de valer.
La clave que estaba en el código original es pública (historial de git): no reutilizarla.

## Revisión rápida

- [ ] Ninguna ruta de datos sin `get_current_user`.
- [ ] Ningún esquema de respuesta con `hashed_password`.
- [ ] Parámetros acotados (`max_length`, `ge`, `le`).
- [ ] SQL siempre con `select()` o `text()` con parámetros `:nombre`, nunca concatenando texto.
- [ ] La caché no guarda nada que dependa del usuario logueado.
- [ ] Ningún secreto con valor real en el código ni en `.env.example`.

## Pendiente (no implementado)

Refresh tokens, roles en endpoints, rate limiting del login. No describirlos como existentes.
