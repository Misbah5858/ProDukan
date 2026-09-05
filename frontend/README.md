# ProDukan Frontend (Next.js)

## Overview

This is the ProDukan web frontend built with Next.js App Router and TypeScript.

- Default URL: http://localhost:3000
- Backend API target: http://localhost:8000/api/v1

## Environment Setup

Copy environment values:

```bash
cp .env.example .env.local
```

Review these keys:

- NEXT_PUBLIC_APP_URL
- NEXT_PUBLIC_API_BASE_URL
- NEXT_PUBLIC_STORE_ROOT_DOMAIN
- NEXT_PUBLIC_STORE_SCHEME

## Run

```bash
pnpm install
pnpm dev
```

## Build and Quality Checks

```bash
pnpm typecheck
pnpm lint
pnpm build
pnpm audit --audit-level=high
```

CI runs these on every pull request (`.github/workflows/ci.yml`), plus a
gitleaks secret scan. `main` is protected: merges require green CI.

## Integration Notes

- Keep API calls in typed client wrappers.
- Handle loading, empty, and error states explicitly.
- Use role-aware rendering for owner, manager, and staff flows.
- Do not rely on frontend checks for authorization.
- Google OAuth callback route is /auth/google/callback.
- Login and signup screens support Google auth launch plus a Last used tag for recent auth method.

# Pro-Dukan-Frontend-
