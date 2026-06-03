# Reports

`GET /api/v1/reports/overview` is the single source of dashboard and report KPIs.
It is owner/manager only and tenant-scoped.

## Parameters

| Name | Notes |
|---|---|
| `start`, `end` | ISO dates, inclusive. Must be sent together; `start <= end`; range ≤ 366 days. |
| `period_days` | Fallback window (7–90, default 14) when no dates are sent. |
| `module` | Repeatable: `sales`, `inventory`, `payroll`. Defaults to all. Unknown values are 422. |

Invalid combinations return `422`: one date without the other, `start > end`,
more than 366 days, or an unknown module.

## Response

- `range_start`, `range_end`, `period_days`, `modules` — the resolved window.
- `summary` — orders/revenue, product count/value/low stock, staff count, paid
  payroll entries, committed/paid payroll.
- `module_distribution` — selected modules only.
- `daily_performance` — one point per calendar day (`YYYY-MM-DD`) in the range.
- `top_products` — top 5 products from paid line items, ranked by line revenue,
  then quantity.

Sales KPIs and top products use `sales_orders.created_at`; payroll KPIs use
`payroll_entries.created_at`; inventory value and product count are a current
snapshot (inventory has no historical valuation). Module filtering zeroes the
unselected KPIs and omits those distribution points.

Top products are computed from `sales_order_items` joined to paid orders, so the
quantities and revenue match the line-item ledger. A product's revenue is the
sum of `line_total_paisa`, not a recomputation from the current price.

## Dashboard consolidation

The dashboard now makes one call (`period_days=14`) instead of four module
overview calls. Products, orders, payroll, and reports cards all read the same
summary, which removes the KPI drift between screens.

## Indexes and performance

The range queries use `ix_sales_orders_shop_created`,
`ix_payroll_entries_shop_created`, `ix_sales_order_items_shop_order`, and
`ix_sales_order_items_shop_product`. Measured locally on PostgreSQL 16 with
5,000 paid orders and 5,000 line items: summary ~1.6 ms, top products ~5.2 ms,
full endpoint p95 ≈ 35 ms (20 runs) once table statistics exist. The test
`test_reports_p95_under_seeded_load` seeds the same volume, runs `ANALYZE`, and
fails if p95 exceeds 500 ms.

Without statistics after a bulk import the planner can pick a nested-loop plan;
`ANALYZE` (or normal autovacuum, which runs within a minute) restores the hash
join plan. Bulk imports should run `ANALYZE sales_orders, sales_order_items`
after loading.

## Exports

`GET /api/v1/reports/export?type=sales|inventory|payroll|audit&format=csv|pdf`
downloads the same tenant-scoped data. Owner/manager only; the audit export is
owner-only. `start`/`end` behave like the overview endpoint (`period_days`
fallback 14); invalid ranges are 422.

- CSV is UTF-8 with a BOM so spreadsheet apps open it directly, capped at 10,000
  rows.
- PDF is A4 landscape with a title, period, header row repeated across pages,
  capped at 2,000 rows.
- Responses carry `Content-Disposition`, `X-Export-Rows`,
  `X-Export-Row-Limit`, and `X-Export-Truncated`. Oversized exports are cut at
  the cap instead of timing out.
- Money columns are integer paisa, matching the database representation.

PDF generation uses ReportLab (BSD) and tests validate the file with pypdf.
