# Session tokens

ProDukan uses a short-lived access token plus a rotating refresh token.

## Cookies

| Cookie | Contents | Lifetime | Path | Flags |
|---|---|---:|---|---|
| `produkan_session` | JWT access token | 15 min | `/` | HttpOnly, Secure (prod), SameSite=Lax |
| `produkan_refresh` | opaque refresh token | 7 days | `/api/v1/auth` | HttpOnly, Secure (prod), SameSite=Lax |

The refresh cookie is only sent to `/api/v1/auth/*`, so it is not attached to
normal API calls.

## Access token

Claims: `sub` (user), `shop_id`, `role`, `auth_method`, `ver` (token version),
`jti`, `exp`. Every authenticated request checks `ver` against
`users.token_version`; bumping the version invalidates all outstanding access
tokens for that user immediately.

## Refresh rotation

- Login, verified signup, and Google auth issue a refresh token in a new family.
- `POST /auth/refresh` validates the hash, marks the old token rotated, and
  issues a new access + refresh pair in the same family.
- Presenting an already-rotated refresh token is treated as theft: the whole
  family is revoked and the request returns `401 Refresh token reuse detected`.
- Refresh tokens are stored as SHA-256 hashes; the raw value exists only in the
  cookie. Expired rows are purged on login/refresh.

## Revocation

- **Logout** (`POST /auth/logout`) revokes all refresh tokens for the user and
  increments `users.token_version`, so both the access and refresh cookies stop
  working server-side. This ends all sessions for that user (safe default).
- **Password change** (`POST /auth/password`) verifies the current password,
  increments `token_version`, revokes all refresh tokens, and issues a fresh
  pair for the current device. Other devices are logged out.
- An access token without `ver`, or with a stale `ver`, is rejected with 401.

## Migration and deployment

The schema change is `alembic/versions/20260406_0008_refresh_tokens.sql`:
`users.token_version` plus the `refresh_tokens` table. Apply it **before**
deploying the new backend, because `create_all` does not add columns to an
existing table.

Existing 7-day tokens do not carry `ver` and are invalid after this change;
users must sign in once after the rollout. That is the documented migration
path for the old single-token sessions.

## Frontend behavior

The API client retries a 401 once: it calls `POST /auth/refresh`, then repeats
the original request. Concurrent 401s share one refresh promise. The refresh
call itself, login, signup, Google, logout, and password endpoints are excluded
from the retry to avoid loops.
