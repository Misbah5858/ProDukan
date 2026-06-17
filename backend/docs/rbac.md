# Role-Based Access Control

ProDukan has three shop roles. Every API route is classified here and enforced
server-side by `app/api/deps/auth.py`; the frontend only mirrors this matrix and
never decides access on its own.

| Role | Intent | Typical actions |
|---|---|---|
| `owner` | Full control of the shop | Profile, member administration, billing-level settings |
| `manager` | Day-to-day operations | Inventory, sales, payroll, reports, website |
| `staff` | Limited operational actions | Record sales, adjust stock, read operational data |

## Rules

- **Default deny.** A protected route must depend on
  `require_authenticated_actor` or `require_actor_roles`. `tests/test_rbac_matrix.py`
  fails when a route is added without a classification.
- **Roles are hierarchical for resources, not for administration.** `owner`
  satisfies every manager action, but only `owner` may change the shop profile or
  manage members.
- **Tenant scope.** Every query is scoped by the actor's `shop_id`; an id from
  another shop returns `404` (not `403`) so existence is not leaked.
- **Staff never see payroll.** Salaries and payroll records are owner/manager
  only, including read routes and per-employee history.
- **Revocation is immediate.** Removing a member deactivates the account, bumps
  `users.token_version`, and revokes refresh tokens, so the next request gets
  `403` and refresh fails.

Legend: `public` = no session required; `session` = any authenticated active
member (`owner`, `manager`, or `staff`); `manager+` = owner or manager; `owner` =
owner only.

## Matrix

| Method | Path | Minimum role |
|---|---|---|
| POST | `/api/v1/auth/signup/start` | public |
| POST | `/api/v1/auth/signup/complete` | public |
| POST | `/api/v1/auth/login` | public |
| POST | `/api/v1/auth/refresh` | public |
| GET | `/api/v1/auth/google/login/url` | public |
| GET | `/api/v1/auth/google/signup/url` | public |
| POST | `/api/v1/auth/google/login` | public |
| POST | `/api/v1/auth/google/signup` | public |
| GET | `/api/v1/auth/me` | session |
| GET | `/api/v1/auth/profile` | session |
| PUT | `/api/v1/auth/profile` | session |
| POST | `/api/v1/auth/password` | session |
| POST | `/api/v1/auth/logout` | public |
| GET | `/api/v1/audit` | owner |
| GET | `/api/v1/notifications` | manager+ |
| GET | `/api/v1/health/live` | public |
| GET | `/api/v1/health/ready` | public |
| GET | `/api/v1/inventory/overview` | session |
| GET | `/api/v1/inventory/items` | session |
| POST | `/api/v1/inventory/items` | manager+ |
| PUT | `/api/v1/inventory/items/{item_id}` | manager+ |
| POST | `/api/v1/inventory/items/{item_id}/adjust` | session |
| GET | `/api/v1/inventory/items/{item_id}/movements` | session |
| DELETE | `/api/v1/inventory/items/{item_id}` | manager+ |
| POST | `/api/v1/inventory/items/dummy-data` | manager+ |
| GET | `/api/v1/payroll/overview` | manager+ |
| GET | `/api/v1/payroll/employees` | manager+ |
| POST | `/api/v1/payroll/employees` | manager+ |
| PUT | `/api/v1/payroll/employees/{employee_id}` | manager+ |
| DELETE | `/api/v1/payroll/employees/{employee_id}` | manager+ |
| GET | `/api/v1/payroll/employees/{employee_id}/history` | manager+ |
| GET | `/api/v1/payroll/entries` | manager+ |
| POST | `/api/v1/payroll/entries` | manager+ |
| POST | `/api/v1/payroll/entries/dummy-data` | manager+ |
| GET | `/api/v1/reports/overview` | manager+ |
| GET | `/api/v1/reports/export` | manager+ (audit export: owner) |
| GET | `/api/v1/sales/overview` | session |
| GET | `/api/v1/sales/orders` | session |
| POST | `/api/v1/sales/orders` | session |
| PATCH | `/api/v1/sales/orders/{order_id}/status` | manager+ |
| POST | `/api/v1/sales/orders/dummy-data` | manager+ |
| GET | `/api/v1/shops/profile` | session |
| PUT | `/api/v1/shops/profile` | owner |
| GET | `/api/v1/shops/members` | manager+ |
| POST | `/api/v1/shops/members` | owner |
| DELETE | `/api/v1/shops/members/{member_id}` | owner |
| GET | `/api/v1/website/templates` | session |
| GET | `/api/v1/website/config` | session |
| PUT | `/api/v1/website/config` | manager+ |
| PUT | `/api/v1/website/template` | manager+ |
| PUT | `/api/v1/website/publish` | manager+ |
| GET | `/api/v1/website/public/{shop_slug}` | public |

Two deliberate choices:

- **Staff adjust stock** (use case 3.3.1 alternative flow) and **staff record
  sales** (use case 3.3.2), because those are the operational actions the SRS
  assigns to staff. Item creation, editing, and deletion stay with manager+.
- **Order cancellation stays manager+** because it restores stock and reverses a
  completed transaction.

## Tests

`tests/test_rbac_matrix.py` proves the matrix three ways:

1. Every registered `/api/v1` route exists in the matrix (route coverage).
2. Anonymous and per-role probes hit every route and assert `401`/`403` only
   where the matrix denies access.
3. Staff-specific and cross-tenant tests assert that payroll, reports, shop
   administration, and item mutations are denied, while sales creation and stock
   adjustment succeed.
