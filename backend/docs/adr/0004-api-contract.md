# ADR-0004: API Contract Decisions

Status: accepted (2026-12-06)

## Context

The SRS/SDD and the implementation disagreed on several contracts. This ADR
records the implemented choice for each conflict so the requirements documents
and the code agree.

| Area | SRS/SDD baseline | Implemented decision |
|---|---|---|
| Backend framework | Django | FastAPI + SQLAlchemy + Alembic. The SRS constraint predates the implementation; the SDD's layering and endpoint behaviour are honoured. |
| Email uniqueness / roles | `RoleAssignment` table, per-shop email | Globally unique `lower(email)`, one shop per user, `users.role`. See ADR-0001. |
| Google OAuth | Sign-in and sign-up | Implemented but frozen: production needs an authorized redirect URI (#29); UI buttons disabled without credentials. |
| Sales statuses | Draft/confirmed/etc. | `pending`, `paid`, `cancelled`. Transitions: pending→paid, pending→cancelled, paid→cancelled; cancelled is terminal. Cancelling restores stock once. |
| Payment methods | Unspecified | Sales: `cash`, `card`, `bank_transfer`, `wallet`. Payroll: `bank_transfer`, `cash`, `wallet`. |
| Payroll records | Free-text employee and cycle | `employees` registry + `period_start`/`period_end`; one entry per employee and period start; legacy fields are derived in responses (migration `0009`). |
| Token lifetimes | Unspecified | Access 15 minutes, refresh 7 days, rotation on refresh, `token_version` invalidation on logout/password change/member revoke. |
| Health paths | `/health/live`, `/health/ready` | Root paths plus `/api/v1/health/*` for compatibility; both probe the database on readiness. |
| Money | Unspecified | Integer paisa everywhere; no floats. |
| Timestamps | Unspecified | Stored UTC (`timestamptz`), serialized ISO-8601. |
| Tenant isolation | `shop_id` mandatory | Application-layer filtering; RLS deferred (ADR-0003). |

## Consequences

- Clients must use the documented enums and statuses; invalid values return 422.
- Existing rows were migrated by revisions `0005`–`0013`, each with a downgrade.
- The SRS/SDD stay as the academic baseline; the traceability matrix and these
  ADRs are the implemented contract. Any further divergence needs a new ADR.
