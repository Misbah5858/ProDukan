# Notifications

`notifications` stores every key-event email the shop tries to deliver, with the
provider result, so the delivery history is queryable instead of being discarded.

## Lifecycle

1. A business service calls one of the `enqueue_*` helpers in
   `app/services/notification_service.py`. The row is added to the same
   transaction as the mutation (`pending`, `attempts = 0`).
2. The endpoint schedules `deliver_notification(id)` with FastAPI
   `BackgroundTasks`, so the HTTP response is never blocked by the provider.
   If the business transaction rolls back, the notification row disappears and
   the task finds nothing to send.
3. Delivery opens its own session and retries up to 3 times with a 1s/5s
   backoff. Success stores `status = sent`, `provider_id`, `sent_at`. Exhausted
   retries store `status = failed` and the provider error (truncated to 300
   characters). The delivery function never raises into the request path.

## Key events and templates

| Event type | Trigger | Template | Dedupe |
|---|---|---|---|
| `payroll.processed` | payroll entry created with `payment_status = paid` | employee, role, net salary, period | none |
| `inventory.low_stock` | stock adjustment leaves quantity at or below reorder level | item, SKU, on-hand, reorder level | one per item per 24h |
| `sales.order_cancelled` | order status moves to `cancelled` | order code, customer, total | none |

Every email goes to the shop owner's email. If the shop has no active owner the
notification is skipped. Templates live in
`app/services/notification_templates.py`.

## Provider

Resend is used when `RESEND_API_KEY` is set. With no key, delivery is marked
failed with "Email provider is not configured"; the business request still
succeeds. `RESEND_FROM_EMAIL` controls the sender.

## Reading delivery history

`GET /api/v1/notifications` (owner or manager, tenant-scoped) returns newest
first with optional `event_type`, `status`, `limit` (1–200) and `offset`.
Items carry the recipient, subject, body, status, provider id, attempts, last
error and timestamps.

## PII

Recipient emails and email bodies are business data stored in the database, not
in application logs. Notification code logs no recipient address; tested by
`tests/test_notifications.py`.

## Retention

Rows are kept with the notification history. Deleting a shop cascades its rows.
Businesses that need a retention window can prune `notifications` by
`created_at`; unlike the audit trail there is no immutability trigger here.
