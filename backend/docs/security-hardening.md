# Security hardening

## Fail-fast configuration

`Settings` refuses to start when:

- `JWT_SECRET` is shorter than 32 characters or is a known placeholder
  (`replace-me`, `changeme`, `secret`, `test-secret-key`, ...).
- `APP_ENV` is not `development`/`test` and `AUTH_COOKIE_SECURE` is false.
- `CORS_ORIGINS` contains `*`.

A misconfigured deployment fails at import with a clear validation error
instead of running with weakened auth.

## Trusted hosts

`TrustedHostMiddleware` uses `TRUSTED_HOSTS`. Production value:

```
TRUSTED_HOSTS=["produkan.app","www.produkan.app","*.produkan.app","backend","localhost","127.0.0.1"]
```

- `produkan.app` / `www.produkan.app`: public site and API.
- `*.produkan.app`: storefront subdomains.
- `backend`: server-side calls from the frontend container.
- `localhost`, `127.0.0.1`: container health checks and local development.

Requests with any other `Host` receive `400 Invalid host header`.

## CORS

Explicit allowlist only (`CORS_ORIGINS`), credentials enabled, methods limited
to `GET/POST/PUT/PATCH/DELETE/OPTIONS`, request headers limited to
`Content-Type` and `Accept`, preflight cached for 10 minutes. A wildcard origin
is rejected at startup.

## CSRF

Cookie auth uses `SameSite=Lax`, and `OriginCheckMiddleware` additionally
rejects unsafe methods (`POST/PUT/PATCH/DELETE`) when a browser sends an
`Origin` or `Referer` outside `CORS_ORIGINS`. Requests with neither header
(server-to-server, curl) are allowed. This blocks cross-site form posts while
keeping the API usable for non-browser clients.

## Security headers

API responses include:

- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `Referrer-Policy: no-referrer`
- `Permissions-Policy: camera=(), microphone=(), geolocation=()`
- `Cross-Origin-Resource-Policy: same-site`
- `Content-Security-Policy: default-src 'none'; frame-ancestors 'none'; ...`
  outside development/test
- `Strict-Transport-Security: max-age=31536000; includeSubDomains` in
  production (Cloudflare also terminates TLS)

The Next.js frontend adds `X-Content-Type-Options`, `X-Frame-Options`,
`Referrer-Policy`, and `Permissions-Policy` to HTML responses via
`next.config.ts`. A nonce-based CSP for the frontend is deferred because
Next.js inline scripts need per-request nonces.

## API docs

`/docs`, `/redoc`, and `/openapi.json` are enabled only when `APP_ENV` is
`development` or `test`. They are `404` in production and staging.

## Password policy

New passwords are 8–128 characters, must contain a letter and a digit, and must
be at most 72 UTF-8 bytes because bcrypt ignores bytes past 72. Existing
passwords are not re-validated on login.

## Production environment checklist

```
APP_ENV=production
AUTH_COOKIE_SECURE=true
JWT_SECRET=<64 random characters>
CORS_ORIGINS=["https://produkan.app","https://www.produkan.app"]
TRUSTED_HOSTS=["produkan.app","www.produkan.app","*.produkan.app","backend","localhost","127.0.0.1"]
```
