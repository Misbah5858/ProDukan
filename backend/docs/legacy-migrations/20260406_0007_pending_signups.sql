CREATE TABLE IF NOT EXISTS pending_signups (
    id VARCHAR(36) PRIMARY KEY,
    owner_name VARCHAR(120) NOT NULL,
    email VARCHAR(255) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    consumed_at TIMESTAMPTZ NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_pending_signups_email
ON pending_signups(email);

CREATE INDEX IF NOT EXISTS ix_pending_signups_expires_at
ON pending_signups(expires_at);
