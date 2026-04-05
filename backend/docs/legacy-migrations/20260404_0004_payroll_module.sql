CREATE TABLE IF NOT EXISTS payroll_entries (
    id VARCHAR(36) PRIMARY KEY,
    shop_id VARCHAR(36) NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    employee_code VARCHAR(40) NOT NULL,
    employee_name VARCHAR(120) NOT NULL,
    role_title VARCHAR(80) NOT NULL,
    cycle_label VARCHAR(7) NOT NULL,
    payment_status VARCHAR(20) NOT NULL,
    payment_method VARCHAR(20) NOT NULL,
    gross_salary_paisa INTEGER NOT NULL,
    bonus_paisa INTEGER NOT NULL DEFAULT 0,
    deductions_paisa INTEGER NOT NULL DEFAULT 0,
    net_salary_paisa INTEGER NOT NULL,
    payout_date DATE NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_payroll_entries_gross_nonnegative CHECK (gross_salary_paisa >= 0),
    CONSTRAINT ck_payroll_entries_bonus_nonnegative CHECK (bonus_paisa >= 0),
    CONSTRAINT ck_payroll_entries_deductions_nonnegative CHECK (deductions_paisa >= 0),
    CONSTRAINT ck_payroll_entries_net_nonnegative CHECK (net_salary_paisa >= 0),
    CONSTRAINT ck_payroll_entries_net_formula CHECK (net_salary_paisa = gross_salary_paisa + bonus_paisa - deductions_paisa),
    CONSTRAINT ck_payroll_entries_status_valid CHECK (payment_status IN ('paid', 'scheduled', 'on_hold')),
    CONSTRAINT ck_payroll_entries_method_valid CHECK (payment_method IN ('bank_transfer', 'cash', 'wallet')),
    CONSTRAINT uq_payroll_entries_shop_cycle UNIQUE (shop_id, employee_code, cycle_label)
);

CREATE INDEX IF NOT EXISTS ix_payroll_entries_shop_id
ON payroll_entries(shop_id);

CREATE INDEX IF NOT EXISTS ix_payroll_entries_shop_status
ON payroll_entries(shop_id, payment_status);

CREATE INDEX IF NOT EXISTS ix_payroll_entries_shop_cycle
ON payroll_entries(shop_id, cycle_label);

CREATE INDEX IF NOT EXISTS ix_payroll_entries_shop_created
ON payroll_entries(shop_id, created_at);
