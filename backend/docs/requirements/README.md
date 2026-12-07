# Requirements Baseline and Traceability

This directory versions the academic baseline with the code:

- `SRS.md` — software requirements specification (snapshot of 2026-12-06).
- `SDD-2026-05-13.pdf` — software design description submitted 2026-05-13.
- `traceability.md` — requirement → implementation → test mapping.
- `../adr/` — decisions where the implementation intentionally diverges.

Canonical copies also live in the project workspace under `docs/`; these copies
are the ones versioned with the backend repository. When the SRS/SDD changes,
update both copies in the same change.

Supervisor sign-off: **pending**. The implementation and this matrix are ready
for review; the sign-off itself is an external approval and is recorded in
`docs/progress/ISSUE-LEDGER.md` when received.

## Traceability matrix

| Requirement | Implementation | Tests / evidence |
|---|---|---|
| SRS 3.2.1 Authentication and access | `app/api/v1/endpoints/auth.py`, `app/services/auth_service.py`; access/refresh cookies, rotation, revocation, rate limits | `test_auth_api.py`, `test_auth_refresh.py`, `test_auth_rate_limit.py`, `test_rbac_matrix.py` |
| 3.2.2 Tenant and shop management | `/shops/profile`, `/shops/members`; `shop_service.py`; migration `0010` | `test_shop_api.py`, cross-tenant cases in every module test |
| 3.2.3 Inventory | `/inventory/items` CRUD, `/adjust`, `/movements`, search/filter/sort; stock ledger; migration `0006`–`0007` | `test_inventory_api.py`, `test_inventory_adjustments.py`, `test_inventory_pagination.py` |
| 3.2.4 Sales | `/sales/orders` with line items, server totals, stock deduction, status transitions; migration `0008` | `test_sales_integrity.py`, `test_sales_status.py` |
| 3.2.5 Payroll | `/payroll/employees`, `/entries`, `/history`; employee registry and periods; migration `0009` | `test_payroll_api.py`, `test_payroll_employees.py` |
| 3.2.6 Reports | `/reports/overview` ranges/modules/top products; `/reports/export` CSV/PDF | `test_reports_api.py`, `test_exports.py`, `docs/performance.md` |
| 3.2.7 Audit and notifications | Append-only `audit_events` + read API; `notifications` + retry; migrations `0011`–`0012` | `test_audit_api.py`, `test_notifications.py` |
| 3.5.4.2 Server-side authorization | `require_authenticated_actor`, `require_actor_roles`; 47-route matrix | `test_rbac_matrix.py`, `docs/rbac.md` |
| 3.5.4.4 Tenant boundary | Actor-derived `shop_id`; tenant-scoped repositories | Cross-tenant 404 tests across modules |
| 3.5.3 Availability / observability | `/health/live`, `/health/ready` DB probe, request IDs, JSON logs, `/metrics` | `test_observability.py`, `docs/observability.md` |
| NFR-01 p95 < 200 ms | Query budgets, SQL aggregation, load test | `docs/performance.md`, `test_reports_p95_under_seeded_load` |
| Data protection | Backup/restore, PII policy, redacted logs | `test_audit_api.py`, `docs/backups.md`, `docs/privacy.md` |
| Website module (extra) | `/website/*`, `/dashboard/website`, Theme Studio | `test_website_api.py`; ADR-0002 |
| Google OAuth | Implemented, frozen pending redirect URI | `test_auth_api.py` (Google URL/state cases); ADR-0004, #29 |
