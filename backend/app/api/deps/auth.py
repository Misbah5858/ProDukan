from dataclasses import dataclass
from typing import Callable

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import decode_access_token
from app.repositories.auth_repository import get_shop_by_id, get_user_by_id_and_shop


@dataclass(frozen=True)
class AuthenticatedActor:
    user_id: str
    shop_id: str
    shop_slug: str
    role: str


def require_authenticated_actor(
    request: Request,
    db: Session = Depends(get_db),
) -> AuthenticatedActor:
    """Return the authenticated actor and tenant context for protected endpoints."""
    token = request.cookies.get(settings.auth_cookie_name)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized",
        )

    claims = decode_access_token(token)
    if not claims:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized",
        )

    user = get_user_by_id_and_shop(db, claims["sub"], claims["shop_id"])
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden",
        )

    if claims["token_version"] != user.token_version:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized",
        )

    shop = get_shop_by_id(db, claims["shop_id"])
    if not shop:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized",
        )

    return AuthenticatedActor(
        user_id=user.id,
        shop_id=shop.id,
        shop_slug=shop.slug,
        role=user.role,
    )


def require_actor_roles(allowed_roles: set[str]) -> Callable:
    def _dependency(
        actor: AuthenticatedActor = Depends(require_authenticated_actor),
    ) -> AuthenticatedActor:
        if actor.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Forbidden",
            )
        return actor

    return _dependency
