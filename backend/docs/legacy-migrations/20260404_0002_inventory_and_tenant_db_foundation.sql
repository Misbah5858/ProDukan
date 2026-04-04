ALTER TABLE shops
ADD COLUMN IF NOT EXISTS tenant_db_name VARCHAR(63);

CREATE UNIQUE INDEX IF NOT EXISTS ix_shops_tenant_db_name
ON shops(tenant_db_name);

CREATE TABLE IF NOT EXISTS inventory_items (
    id VARCHAR(36) PRIMARY KEY,
    shop_id VARCHAR(36) NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    name VARCHAR(120) NOT NULL,
    sku VARCHAR(64) NOT NULL,
    category VARCHAR(80) NOT NULL DEFAULT 'General',
    unit_price_paisa INTEGER NOT NULL,
    stock_quantity INTEGER NOT NULL DEFAULT 0,
    reorder_level INTEGER NOT NULL DEFAULT 0,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_inventory_items_price_nonnegative CHECK (unit_price_paisa >= 0),
    CONSTRAINT ck_inventory_items_stock_nonnegative CHECK (stock_quantity >= 0),
    CONSTRAINT ck_inventory_items_reorder_nonnegative CHECK (reorder_level >= 0),
    CONSTRAINT uq_inventory_items_shop_sku UNIQUE (shop_id, sku)
);

CREATE INDEX IF NOT EXISTS ix_inventory_items_shop_id
ON inventory_items(shop_id);

CREATE INDEX IF NOT EXISTS ix_inventory_items_shop_category
ON inventory_items(shop_id, category);

CREATE INDEX IF NOT EXISTS ix_inventory_items_shop_created
ON inventory_items(shop_id, created_at);
