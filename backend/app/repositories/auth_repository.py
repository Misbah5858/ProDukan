from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.orm import Session

from app.models.pending_signup import PendingSignup
from app.models.refresh_token import RefreshToken
from app.models.shop import Shop
from app.models.user import User


def get_shop_by_slug(db: Session, slug: str) -> Shop | None:
    statement = select(Shop).where(Shop.slug == slug)
    return db.scalar(statement)


def get_shop_by_id(db: Session, shop_id: str) -> Shop | None:
    statement = select(Shop).where(Shop.id == shop_id)
    return db.scalar(statement)


def create_shop(
    db: Session,
    name: str,
    slug: str,
) -> Shop:
    shop = Shop(name=name, slug=slug)
    db.add(shop)
    db.flush()
    return shop


def get_user_by_shop_and_email(db: Session, shop_id: str, email: str) -> User | None:
    statement = select(User).where(
        User.shop_id == shop_id, func.lower(User.email) == email.strip().lower()
    )
    return db.scalar(statement)


def get_user_by_email(db: Session, email: str) -> User | None:
    statement = select(User).where(func.lower(User.email) == email.strip().lower())
    return db.scalar(statement)


def get_user_by_id_and_shop(db: Session, user_id: str, shop_id: str) -> User | None:
    statement = select(User).where(User.id == user_id, User.shop_id == shop_id)
    return db.scalar(statement)


def create_owner_user(
    db: Session, shop_id: str, full_name: str, email: str, password_hash: str
) -> User:
    user = User(
        shop_id=shop_id,
        full_name=full_name,
        email=email,
        password_hash=password_hash,
        role="owner",
        is_active=True,
    )
    db.add(user)
    db.flush()
    return user


def create_pending_signup(
    db: Session,
    *,
    owner_name: str,
    email: str,
    password_hash: str,
    expires_at: datetime,
) -> PendingSignup:
    pending_signup = PendingSignup(
        owner_name=owner_name,
        email=email,
        password_hash=password_hash,
        expires_at=expires_at,
    )
    db.add(pending_signup)
    db.flush()
    return pending_signup


def get_pending_signup(db: Session, pending_signup_id: str) -> PendingSignup | None:
    statement = select(PendingSignup).where(PendingSignup.id == pending_signup_id)
    return db.scalar(statement)


def consume_pending_signup(db: Session, pending_signup_id: str) -> bool:
    result = db.execute(
        update(PendingSignup)
        .where(
            PendingSignup.id == pending_signup_id,
            PendingSignup.consumed_at.is_(None),
        )
        .values(consumed_at=datetime.now(UTC))
    )
    return result.rowcount == 1


def delete_pending_signup(db: Session, pending_signup_id: str) -> None:
    db.execute(delete(PendingSignup).where(PendingSignup.id == pending_signup_id))


def purge_stale_pending_signups(db: Session, *, older_than_days: int = 1) -> int:
    cutoff = datetime.now(UTC) - timedelta(days=older_than_days)
    result = db.execute(
        delete(PendingSignup).where(
            or_(
                PendingSignup.expires_at < cutoff,
                PendingSignup.consumed_at < cutoff,
            )
        )
    )
    return result.rowcount


def create_refresh_token(
    db: Session,
    *,
    user_id: str,
    shop_id: str,
    family_id: str,
    token_hash: str,
    expires_at: datetime,
    auth_method: str = "password",
) -> RefreshToken:
    refresh_token = RefreshToken(
        user_id=user_id,
        shop_id=shop_id,
        family_id=family_id,
        auth_method=auth_method,
        token_hash=token_hash,
        expires_at=expires_at,
    )
    db.add(refresh_token)
    db.flush()
    return refresh_token


def get_refresh_token_by_hash(db: Session, token_hash: str) -> RefreshToken | None:
    statement = select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    return db.scalar(statement)


def rotate_refresh_token(
    db: Session, token_id: str, *, replaced_by_id: str
) -> bool:
    result = db.execute(
        update(RefreshToken)
        .where(
            RefreshToken.id == token_id,
            RefreshToken.rotated_at.is_(None),
            RefreshToken.revoked_at.is_(None),
        )
        .values(rotated_at=datetime.now(UTC), replaced_by_id=replaced_by_id)
    )
    return result.rowcount == 1


def revoke_refresh_family(db: Session, family_id: str) -> None:
    db.execute(
        update(RefreshToken)
        .where(
            RefreshToken.family_id == family_id,
            RefreshToken.revoked_at.is_(None),
        )
        .values(revoked_at=datetime.now(UTC))
    )


def revoke_all_refresh_tokens(db: Session, user_id: str) -> None:
    db.execute(
        update(RefreshToken)
        .where(
            RefreshToken.user_id == user_id,
            RefreshToken.revoked_at.is_(None),
        )
        .values(revoked_at=datetime.now(UTC))
    )


def purge_expired_refresh_tokens(db: Session) -> int:
    result = db.execute(
        delete(RefreshToken).where(RefreshToken.expires_at < datetime.now(UTC))
    )
    return result.rowcount


def bump_user_token_version(db: Session, user_id: str) -> None:
    db.execute(
        update(User)
        .where(User.id == user_id)
        .values(token_version=User.token_version + 1)
    )


def create_shop_user(
    db: Session,
    *,
    shop_id: str,
    full_name: str,
    email: str,
    password_hash: str,
    role: str,
) -> User:
    user = User(
        shop_id=shop_id,
        full_name=full_name,
        email=email,
        password_hash=password_hash,
        role=role,
        is_active=True,
    )
    db.add(user)
    db.flush()
    return user


def list_shop_members(db: Session, *, shop_id: str) -> list[User]:
    statement = (
        select(User)
        .where(User.shop_id == shop_id)
        .order_by(User.role, User.full_name)
    )
    return list(db.scalars(statement).all())


def get_shop_owner_email(db: Session, *, shop_id: str) -> str | None:
    statement = (
        select(User.email)
        .where(
            User.shop_id == shop_id,
            User.role == "owner",
            User.is_active.is_(True),
        )
        .order_by(User.created_at)
        .limit(1)
    )
    return db.scalar(statement)
