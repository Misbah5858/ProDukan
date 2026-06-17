# Stock ledger

Stock is never written as an absolute number except when an item is created.
Every later change is a delta recorded in `stock_entries`.

## Table

| Column | Notes |
|---|---|
| `shop_id`, `item_id` | tenant scope; cascade on item/shop delete |
| `delta` | non-zero integer, negative for stock leaving |
| `reason` | `sale`, `restock`, `manual_edit`, `correction`, `damage`, ... |
| `reference_type`, `reference_id` | optional pair, e.g. `order`/`ORD-123` |
| `created_by` | actor user id, null if the user is removed |
| `created_at` | server time |

## Endpoints

- `POST /api/v1/inventory/items/{id}/adjust` — owner/manager. Body:
  `{"delta": -1, "reason": "sale", "reference_type": "order", "reference_id": "ORD-1"}`.
  Applies the delta atomically with `UPDATE ... WHERE stock_quantity + delta >= 0`
  and returns the item plus the ledger entry. Insufficient stock is `409` and
  writes nothing.
- `GET /api/v1/inventory/items/{id}/movements?limit=50` — any authenticated
  member of the shop. Newest first.
- `PUT /api/v1/inventory/items/{id}` is metadata-only. It still accepts
  `stock_quantity` for older clients, but a value different from the stored one
  returns `409` with "Use the stock adjustment endpoint to change stock".
- `DELETE /api/v1/inventory/items/{id}` deactivates the item (`is_active=false`).
  The row and its ledger stay for history; `?status=active` hides it.

## Concurrency

The delta is applied by a single conditional `UPDATE ... RETURNING`, so two
concurrent decrements cannot both succeed when only one unit remains. The losing
request gets `409` and no ledger row.

## Rollback

`alembic downgrade 0005` drops `stock_entries`. Item stock levels are unchanged;
the history is lost.
