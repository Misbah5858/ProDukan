CREATE TABLE IF NOT EXISTS shop_websites (
    id VARCHAR(36) PRIMARY KEY,
    shop_id VARCHAR(36) NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    template_key VARCHAR(40) NOT NULL,
    website_title VARCHAR(140) NOT NULL,
    hero_title VARCHAR(180) NOT NULL,
    hero_subtitle VARCHAR(400) NOT NULL,
    about_text TEXT NOT NULL,
    contact_phone VARCHAR(30) NOT NULL,
    contact_whatsapp VARCHAR(30) NULL,
    primary_color VARCHAR(7) NOT NULL,
    accent_color VARCHAR(7) NOT NULL,
    is_published BOOLEAN NOT NULL DEFAULT FALSE,
    published_at TIMESTAMPTZ NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_shop_websites_primary_color_len CHECK (length(primary_color) = 7),
    CONSTRAINT ck_shop_websites_accent_color_len CHECK (length(accent_color) = 7),
    CONSTRAINT uq_shop_websites_shop_id UNIQUE (shop_id)
);

CREATE INDEX IF NOT EXISTS ix_shop_websites_shop_id
ON shop_websites(shop_id);

CREATE INDEX IF NOT EXISTS ix_shop_websites_shop_updated
ON shop_websites(shop_id, updated_at);
