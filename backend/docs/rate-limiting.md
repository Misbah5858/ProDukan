# Authentication rate limiting

The API limits authentication traffic per client IP and, where the request
carries an email, per email address. Limits are fixed windows held in process
memory.

## Scopes and defaults

| Scope | Endpoint(s) | Per IP | Per email |
|---|---|---:|---:|
| `login` | `POST /auth/login` | 5 / 60s | 20 / 3600s |
| `signup` | `POST /auth/signup/start` | 5 / 60s | 3 / 3600s |
| `complete` | `POST /auth/signup/complete` | 10 / 60s | — |
| `refresh` | `POST /auth/refresh` | 10 / 60s | — |
| `google` | `POST /auth/google/login`, `POST /auth/google/signup` | 10 / 60s | — |

When a limit is exceeded the API returns:

```
HTTP/1.1 429 Too Many Requests
Retry-After: <seconds>
{"detail": "Too many requests. Please try again later."}
```

The window resets automatically; there is no permanent lockout. A valid login
succeeds after the cooldown.

## Configuration

All limits are environment variables (see `app/core/config.py`):

```
RATE_LIMIT_ENABLED=true
RATE_LIMIT_LOGIN_IP_LIMIT=5
RATE_LIMIT_LOGIN_IP_WINDOW_SECONDS=60
RATE_LIMIT_LOGIN_EMAIL_LIMIT=20
RATE_LIMIT_LOGIN_EMAIL_WINDOW_SECONDS=3600
RATE_LIMIT_SIGNUP_IP_LIMIT=5
RATE_LIMIT_SIGNUP_IP_WINDOW_SECONDS=60
RATE_LIMIT_SIGNUP_EMAIL_LIMIT=3
RATE_LIMIT_SIGNUP_EMAIL_WINDOW_SECONDS=3600
RATE_LIMIT_COMPLETE_IP_LIMIT=10
RATE_LIMIT_COMPLETE_IP_WINDOW_SECONDS=60
RATE_LIMIT_GOOGLE_IP_LIMIT=10
RATE_LIMIT_GOOGLE_IP_WINDOW_SECONDS=60
```

## Client IP behind the Cloudflare tunnel

Production request path:

```
client -> Cloudflare -> cloudflared (host) -> nginx (produkan-proxy) -> backend
```

The backend trusts headers in this order:

1. `CF-Connecting-IP` — set by Cloudflare to the real client IP; preferred.
2. `X-Forwarded-For` — first entry; nginx appends the immediate peer.
3. `X-Real-IP` — set by nginx to the immediate peer.
4. The socket peer address (local development).

`CF-Connecting-IP` is authoritative in production because Cloudflare sets it
and clients cannot override it through the tunnel. The backend is not published
directly; only `produkan-proxy` reaches it on the Docker network. If the
backend is ever exposed directly, strip client-supplied forwarding headers at
the edge before they reach the API.

## Operational limits

The limiter is per process and resets on restart. The production stack runs a
single uvicorn worker, so the limits apply to the whole service. If the API is
scaled to multiple workers or replicas, move the counters to a shared store
(Redis) so limits are enforced globally.

```
shortcut: in-memory per-process counters, move to Redis when the API runs more than one worker or replica
```
