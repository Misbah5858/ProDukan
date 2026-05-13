# ADR-0002: Scope of Extras

Status: accepted (2026-12-06)

## Context

Several implemented features sit outside the SRS/SDD matrix: the website
builder and storefront, Theme Studio, the public marketing page, Google OAuth,
dummy-data endpoints, per-module overview endpoints, and the unused
tenant-database naming. #28 asks for a keep/freeze/cut decision per extra.

## Decision

| Extra | Decision | Rationale |
|---|---|---|
| Website builder + storefront (`/website`, `/dashboard/website`) | **Keep** | Fully implemented, tenant-scoped, covered by RBAC; it is a product differentiator. Treat as an approved extension in the traceability matrix. |
| Theme Studio (`/dashboard/customization`) | **Keep** | Part of the website module; owner/manager writes, staff read. |
| Public marketing landing (`/`) | **Keep** | Static entry point; no tenant data. |
| Google OAuth | **Freeze** | Code stays, but production cannot work until the redirect URI is registered (#29). UI buttons are disabled when credentials are absent. Remove if not configured by sign-off. |
| Dummy-data endpoints | **Freeze (non-production only)** | Backend returns 404 when `APP_ENV=production`; the inventory UI hides the control in production builds. Kept for local QA and tests. |
| Per-module overview endpoints | **Keep, justified** | Inventory/sales/payroll overviews return module-specific breakdowns (categories, payment mix, staff counts) that the consolidated reports endpoint does not. Reports remains the single source for cross-module KPIs and the dashboard. |
| `tenant_db_name` + tenant-database service | **Cut** | Never used to connect; removed with migration `0013` (drops the column, deletes the service). |

## Consequences

- The scope boundary is explicit: website/storefront and Theme Studio are
  supported extras, not accidental code.
- Dummy data can no longer be created in production, so demo rows must be
  seeded by an operator or migration.
- Removing `tenant_db_name` simplifies shop creation and the authenticated
  actor; a future database-per-tenant design would need a new ADR.
- The per-module overview endpoints remain a stable API for the module screens.
