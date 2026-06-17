# Inventory listing

`GET /api/v1/inventory/items` returns one page plus the total for the filters.

| Param | Values | Default |
|---|---|---|
| `q` | name/SKU/category substring, case-insensitive, `%` and `_` are literal | none |
| `category` | exact category | none |
| `status` | `all`, `active`, `inactive` | `all` |
| `sort` | `created_at`, `updated_at`, `name`, `stock_quantity`, `unit_price_paisa`, each optionally prefixed with `-` for descending | `-updated_at` |
| `limit` | 1–100 | 20 |
| `offset` | 0–10000 | 0 |

Response:

```json
{ "items": [...], "total": 42, "limit": 20, "offset": 0 }
```

`total` is the count for the same filters, so the UI can render "1–20 of 42".

Indexes: `ix_inventory_items_shop_created`, `ix_inventory_items_shop_category`,
`ix_inventory_items_shop_active`, and the unique `(shop_id, sku)` constraint.
Search is a `LIKE '%term%'`, which does not use a b-tree index; for very large
tenants add a `pg_trgm` GIN index on `name` and `sku`.

Tenant isolation: every query starts with `shop_id = actor.shop_id`. Filters can
only narrow that set, so cross-tenant rows cannot appear.
