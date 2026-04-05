CREATE TABLE IF NOT EXISTS sales_orders (
    id VARCHAR(36) PRIMARY KEY,
    shop_id VARCHAR(36) NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    order_code VARCHAR(40) NOT NULL,
    customer_name VARCHAR(120) NOT NULL,
    status VARCHAR(20) NOT NULL,
    payment_method VARCHAR(20) NOT NULL,
    total_amount_paisa INTEGER NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_sales_orders_total_nonnegative CHECK (total_amount_paisa >= 0),
    CONSTRAINT ck_sales_orders_status_valid CHECK (status IN ('paid', 'pending', 'cancelled')),
    CONSTRAINT uq_sales_orders_shop_code UNIQUE (shop_id, order_code)
);

CREATE INDEX IF NOT EXISTS ix_sales_orders_shop_id
ON sales_orders(shop_id);

CREATE INDEX IF NOT EXISTS ix_sales_orders_shop_status
ON sales_orders(shop_id, status);

CREATE INDEX IF NOT EXISTS ix_sales_orders_shop_created
ON sales_orders(shop_id, created_at);
