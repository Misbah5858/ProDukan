# ADR-0001: Globally unique email, one shop per user

- Status: accepted
- Date: 2026-12-06
- Issue: B06 (#10)
- Deciders: product owner, engineering

## Context

SRS §3.2.2 and SDD §4.2 describe a globally unique email address and a
RoleAssignment per shop. The code enforced unique `(shop_id, email)` and stored
one `shop_id` on `users`, so the same email could own multiple shops.

The product has no requirement for one person to work in several shops, and the
login flow already requires a shop slug. Building multi-shop membership would
change login, token claims, tenant scoping, and the frontend.

## Decision

One account per email address. Each user belongs to exactly one shop and holds
exactly one role (`owner`, `manager`, or `staff`).

- Uniqueness is enforced by a unique index on `lower(email)` in `users`, so
  `Owner@Example.com` and `owner@example.com` cannot create two accounts.
- Signup start and Google signup check for an existing email and return `409`
  instead of creating a second account.
- The database constraint remains the backstop for races; signup completion
  maps the integrity error to `409`.
- Login stays shop-scoped. An account in another shop cannot be used to log in
  to this shop, so a stolen password does not cross tenants.

## Deviation from SDD §4.2

SRS/SDD describe a RoleAssignment entity to allow multiple shops per user. This
ADR records that, for the FYP scope, the role lives on `users` and a user has a
single shop. If multi-shop membership becomes a product requirement, add a
`shop_members` table, move `role` there, drop `users.shop_id`/`users.role`, and
change login to select a shop after authentication. That is a new ADR.

## Migration plan

Revision `0005_global_user_email`:

```sql
DROP CONSTRAINT uq_users_shop_email ON users;
CREATE UNIQUE INDEX uq_users_email_lower ON users (lower(email));
```

- Existing data: duplicates in either case cannot exist because the index
  creation fails. Before deploying, run
  `SELECT lower(email), count(*) FROM users GROUP BY 1 HAVING count(*) > 1;`
  and resolve any rows by hand (merge or rename) before the migration.
- Production and local both had no duplicates when this was applied.
- Rollback: `alembic downgrade 0004` drops the index and restores
  `UNIQUE (shop_id, email)`. Data is unchanged, so no re-insert is needed.

## Consequences

- Password recovery and future email-based features can look up one account by
  email.
- Managers and staff are created inside their shop (see #18); they cannot hold
  a second shop.
- The `ix_users_shop_email` index stays for shop-scoped lookups.

## Tests

- `test_signup_start_rejects_existing_email` — duplicate, different case, `409`.
- `test_signup_complete_rejects_duplicate_email` — constraint backstop, `409`.
- `test_migrations` asserts the schema is at head after `alembic upgrade`.
