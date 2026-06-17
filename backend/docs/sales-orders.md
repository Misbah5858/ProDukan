# Sales orders

An order is created from line items. The server owns all money and stock math.

## Create

`POST /api/v1/sales/orders` (owner/manager)

```json
{
  "customer_name": "Walk-in Customer",
  "status": "paid",
  "payment_method": "cash",
  "items": [
    { "product_id": "uuid", "quantity": 2 },
    { "product_id": "uuid", "quantity": 1 }
  ]
}
```

- `items` is required, 1–50 lines, each product at most once, quantity 1–10000.
- `order_code` is optional; when omitted the server generates `ORD-XXXXXXXX`.
- `total_amount_paisa` is not accepted. Client-supplied totals are ignored;
  the response total is `sum(unit_price_paisa * quantity)` from the products.
- Each line snapshots `product_name`, `product_sku`, and `unit_price_paisa`, so
  later product edits do not rewrite history.

One transaction writes the order, its lines, one `stock_entries` row per line
(`reason = "sale"`, `reference_type = "order"`), and decrements stock with the
same conditional update used by the adjustment endpoint.

## Failure modes

| Case | Status | Nothing written |
|---|---|---|
| product not in this shop, or inactive | 409 | yes |
| insufficient stock for any line | 409 | yes, all lines roll back |
| duplicate product in `items` | 422 | yes |
| empty `items` | 422 | yes |
| duplicate `order_code` | 409 | yes |

## Read

`GET /api/v1/sales/orders` returns recent orders with their lines. Existing
orders created before line items existed return `items: []`.

## Rollback

`alembic downgrade 0007` drops `sales_order_items`. Orders keep their totals and
stock is not restored; the line history is lost.

## Status transitions

`PATCH /api/v1/sales/orders/{id}/status` (owner/manager)

| From | Allowed to |
|---|---|
| `pending` | `paid`, `cancelled` |
| `paid` | `cancelled` |
| `cancelled` | — (terminal) |

- Repeating the current status returns `200` without any write, so retries are safe.
- Moving to `cancelled` restores each line's quantity through `apply_stock_delta`
  and writes one `stock_entries` row per line with `reason = "order_cancel"`.
- Any other move returns `409`; missing or foreign orders return `404`.
- The status change is a single conditional `UPDATE ... WHERE status = :from`,
  so two concurrent cancels restore stock once; the loser re-reads and returns
  the idempotent `200`.
