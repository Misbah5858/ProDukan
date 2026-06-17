# Payroll

## Employees

`employees` is the registry: `id`, `shop_id`, `code`, `name`, `role_title`,
`phone`, `is_active`.

| Route | Role | Notes |
|---|---|---|
| `GET /api/v1/payroll/employees?status=all\|active\|inactive` | owner/manager | list |
| `POST /api/v1/payroll/employees` | owner/manager | `code` optional, generated as `EMP-XXXXXX`; duplicate code 409 |
| `PUT /api/v1/payroll/employees/{id}` | owner/manager | metadata + `is_active` |
| `DELETE /api/v1/payroll/employees/{id}` | owner/manager | soft deactivate, history kept |
| `GET /api/v1/payroll/employees/{id}/history` | owner/manager | entries newest period first |

Every route is tenant-scoped; an employee id from another shop returns 404.

## Entries

`POST /api/v1/payroll/entries` takes `employee_id`, `period_start`, `period_end`,
amounts, status and method. Net pay is still computed server-side and enforced by
a check constraint. One entry per `(shop_id, employee_id, period_start)`;
a duplicate is 409. `period_end` must not precede `period_start` (422).

Responses keep the legacy `employee_code`, `employee_name`, `role_title` and
`cycle_label` fields (derived from the employee and `period_start`) so existing
readers keep working.

## Migration

Revision `0009` backfills one employee per `(shop_id, employee_code)` using the
earliest row's name and role, derives `period_start`/`period_end` from the old
`YYYY-MM` label, then drops the free-text columns. A downgrade restores the old
columns from the employee and period; a typo in a name that differed between
rows resolves to the earliest value. Verified on a scratch database with three
legacy rows.
