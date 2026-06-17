# Privacy and Data Retention

ProDukan stores shop operations data for the shop that owns it. This policy
covers what is stored, how long it is kept, and how to remove it.

## Data inventory

| Data | Table | Retention |
|---|---|---|
| Account name, email, password hash, role | `users` | While the account is active; removed on account deletion |
| Shop name, address, contact email/phone | `shops` | While the shop is active |
| Inventory, sales, payroll, website content | module tables | While the shop is active; deleted with the shop |
| Audit trail (redacted metadata) | `audit_events` | 365 days (immutable; pruned by the DB owner) |
| Notification delivery history | `notifications` | 365 days |
| Pending signups / refresh tokens | `pending_signups`, `refresh_tokens` | 30 days / 7 days, purged on use or expiry |
| Application logs (JSON, no PII) | log collector | 30 days |
| Database backups | off-host storage | 30 days local, 90 days off-host |

Customer names in sales orders and employee names in payroll are business
records required to run the shop; they are not used for marketing.

## PII handling rules

- Passwords are bcrypt hashes; plaintext is never stored or logged.
- Audit metadata redacts `email`, `phone`, `full_name`, `customer_name`,
  `address`, `password`, `token`, and `authorization` at any depth, and truncates
  strings to 500 characters. Request logs contain only method, route template,
  status, duration, and request id.
- Email bodies and recipient addresses are stored only in `notifications`, not in
  logs.
- Backups and database volumes are encrypted at rest; access is limited to the
  operator account and the deployment host.
- API access is tenant-scoped and role-checked; exports are owner/manager only,
  and the audit export is owner-only.

## Deletion

1. Owner requests deletion; verify ownership out of band.
2. Delete the shop: `DELETE FROM shops WHERE id = ...`. Foreign keys cascade to
   inventory, sales, payroll, website, notifications, users, and audit rows.
   `audit_events.shop_id` uses `ON DELETE RESTRICT`, so disable the append-only
   trigger as the database owner and delete the shop's audit rows first. Record
   the deletion in the operations log.
3. Remove the shop's backups only through retention expiry; do not restore a
   deleted shop from a backup unless the owner asks.
4. Refresh tokens and pending signups for the deleted users are removed by the
   cascade; access tokens stop working because the user row is gone.

Account-only deletion (a member leaving a shop) is a soft revoke: the user is
set inactive, `token_version` is bumped, and refresh tokens are revoked. Hard
delete of the user row after the shop closes follows the same procedure.

## Breach response

1. Rotate `JWT_SECRET`, database credentials, Resend key, and `METRICS_TOKEN`.
2. Revoke all refresh tokens (`refresh_tokens`) and bump `token_version` for
   affected users.
3. Restore from the last verified backup if data was corrupted.
4. Preserve logs and audit rows for the incident review; notify affected shops
   as required by applicable law.

## Requests

Data export and deletion requests go through the shop owner. The operator
verifies identity, performs the procedure above, and records the action in the
audit trail where possible.
