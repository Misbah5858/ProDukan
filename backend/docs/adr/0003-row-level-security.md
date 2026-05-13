# ADR-0003: Row-Level Security

Status: accepted (2026-12-06)

## Context

Tenant isolation is enforced by `shop_id` filters in repositories, always from
the authenticated actor, never from client input. A missing filter would leak
data across shops. #30 asks whether PostgreSQL RLS should enforce this at the
database layer.

## Options

**A. Application-layer filtering (current)**
- Every repository takes `shop_id`; handlers derive it from the JWT.
- Tests cover cross-tenant reads/writes per module and the 47-route RBAC matrix.
- Cost: relies on code review; one forgotten filter is a leak.
- No plumbing, pooling, or migration complexity; one database role.

**B. PostgreSQL RLS on every tenant table**
- Add `SET LOCAL app.shop_id` per request and policies `shop_id = current_setting('app.shop_id')::text`.
- Benefit: a missing filter still returns no rows.
- Cost: every transaction must set the variable (including background jobs and
  migrations), connection pooling requires reset-on-checkout, table owners
  bypass RLS unless `FORCE ROW LEVEL SECURITY` is set, every new table needs a
  policy, and tests must run as a non-owner role. RLS also complicates the
  append-only audit trigger and restore drills.

## Decision

**Adopt A now, revisit B when the deployment becomes multi-tenant at scale or a
compliance requirement mandates database-enforced isolation.**

Compensating controls:

1. `shop_id` is always taken from `AuthenticatedActor`, never from request
   bodies, query params, or path ids.
2. Every repository query includes `shop_id`; cross-tenant ids return 404.
3. `tests/test_rbac_matrix.py` proves role behavior on every route.
4. Module tests assert cross-tenant isolation (inventory, sales, payroll, shop,
   audit, notifications, reports, exports).
5. Review checklist requires a tenant filter for every new query; the AGENTS.md
   invariant says "tenant-scope every query".
6. Foreign keys and unique constraints include `shop_id` where appropriate.

## Revisit triggers

- More than one database role or a second product on the same database.
- A compliance requirement for defense-in-depth isolation.
- A tenant-isolation incident or a near miss in review.

## Consequences

No schema change now. The decision is documented so RLS is a deliberate
deferral, not an oversight. If adopted, start with `inventory_items`,
`sales_orders`, `payroll_entries`, and their children, run tests as a dedicated
non-owner role, and keep migrations on the owner role.
