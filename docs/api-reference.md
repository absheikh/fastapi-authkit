# API Reference

## `AuthManager`

### `AuthManager(...)`

Constructor parameters:

- `secret_key`: `str`  
- `algorithm`: `str`  
- `access_token_expire_minutes`: `int`  
- `refresh_token_expire_days`: `int`  

### `login(username: str, password: str) -> dict`

Authenticate a user and return:
- `access_token` (JWT)  
- `refresh_token`  

### `register(username: str, password: str) -> dict`

Create a new user.

### `refresh_token(refresh_token: str) -> dict`

Validate and rotate refresh token.

### `require_auth` dependency

Use as `Depends(require_auth)` to protect endpoints. Returns `User` instance.

### `require_role(role: str)`

Decorator to enforce that the current user’s role matches or is higher.

---

## Model Schemas

| Model | Fields |
|---|---|
| `User` | `id`, `username`, `password_hash`, `is_active`, `role` |
| `Token` | `access_token`, `refresh_token`, `token_type` |