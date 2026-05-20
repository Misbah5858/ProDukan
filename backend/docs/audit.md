# Audit Trail

`audit_events` is an append-only record of sensitive actions. Rows are written by
`app/core/audit.py`; the API role can insert and read them, but PostgreSQL
rejects any `UPDATE` or `DELETE` through the `audit_events_append_only` trigger.

## What is recorded

| Module | Event types |
|---|---|
| Auth | `auth.signup_start`, `auth.signup_complete`, `auth.login`, `auth.google_login`, `auth.google_signup`, `auth.refresh`, `auth.refresh_reuse`, `auth.logout`, `auth.password_change` |
| Inventory | `inventory.item_create`, `inventory.item_update`, `inventory.item_deactivate`, `inventory.stock_adjust`, `inventory.dummy_data_create` |
| Sales | `sales.order_create`, `sales.order_status` |
| Payroll | `payroll.employee_create`, `payroll.employee_update`, `payroll.employee_deactivate`, `payroll.entry_create`, `payroll.dummy_data_create` |
| Shop | `shop.profile_update`, `shop.member_create`, `shop.member_revoke` |
| Website | `website.config_update`, `website.template_select`, `website.publish_toggle` |

Each row stores `shop_id`, `actor_user_id`, `event_type`, `outcome`
(`success`, `failed`, `conflict`), optional `entity_type` / `entity_id`, a JSONB
`metadata` document and `created_at`.

## Transactional guarantees

- **Successful mutations**: `record_audit_event(db, ...)` adds the row to the
  caller's session and the service commits once. If the mutation rolls back, the
  audit row rolls back with it.
- **Failed or denied attempts**: `record_failed_audit_event(...)` commits on its
  own session so the row survives the request rollback. Write failures are
  logged and never mask the original error.
- **Immutability**: the trigger raises on every row `UPDATE` and `DELETE`, for
  every role including the table owner. `TRUNCATE` is not a row operation and is
  reserved for database maintenance.

## Reading the trail

`GET /api/v1/audit` (owner only, tenant-scoped) returns newest first:

| Query | Notes |
|---|---|
| `event_type`, `outcome`, `entity_type`, `entity_id`, `actor_user_id` | exact match |
| `created_from`, `created_to` | ISO-8601; naive values are treated as UTC |
| `limit` | 1–200, default 50 |
| `offset` | default 0 |

The response is `{ items, total }`. Ids from another shop are never visible
because every query filters on the actor's `shop_id`.

## PII

Metadata is redacted before it is stored or logged. Keys such as `email`,
`phone`, `full_name`, `customer_name`, `address`, `password`, `token` and
`authorization` become `[redacted]` at any nesting depth, and string values are
truncated to 500 characters. Audit logs therefore never contain account,
customer or credential data.

## Retention

Audit rows are retained by default (policy: 365 days, reviewed annually). There
is no automatic deletion path, because the application role cannot delete audit
rows. Pruning older records is a database-owner maintenance task:

```sql
ALTER TABLE audit_events DISABLE TRIGGER audit_events_append_only;
DELETE FROM audit_events WHERE created_at < now() - interval '365 days';
ALTER TABLE audit_events ENABLE TRIGGER audit_events_append_only;
```

This runs outside application code and should be recorded in the operations log.
Archive the deleted range first if the retention policy requires it.
