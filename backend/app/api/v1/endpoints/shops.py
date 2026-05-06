from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps.auth import (
    AuthenticatedActor,
    require_actor_roles,
    require_authenticated_actor,
)
from app.core.database import get_db
from app.schemas.shop import (
    ShopMemberCreateRequest,
    ShopMemberDeleteResponse,
    ShopMemberListResponse,
    ShopMemberResponse,
    ShopProfileResponse,
    ShopProfileUpdateRequest,
)
from app.services.shop_service import ShopService


router = APIRouter()


@router.get("/profile", response_model=ShopProfileResponse)
def get_shop_profile(
    actor: AuthenticatedActor = Depends(require_authenticated_actor),
    db: Session = Depends(get_db),
) -> ShopProfileResponse:
    """Return the authenticated shop's profile."""
    return ShopService(db).get_profile(shop_id=actor.shop_id)


@router.put("/profile", response_model=ShopProfileResponse)
def update_shop_profile(
    payload: ShopProfileUpdateRequest,
    actor: AuthenticatedActor = Depends(require_actor_roles({"owner"})),
    db: Session = Depends(get_db),
) -> ShopProfileResponse:
    """Update shop profile fields; owner only."""
    return ShopService(db).update_profile(
        shop_id=actor.shop_id,
        actor_user_id=actor.user_id,
        payload=payload,
    )


@router.get("/members", response_model=ShopMemberListResponse)
def list_shop_members(
    actor: AuthenticatedActor = Depends(require_actor_roles({"owner", "manager"})),
    db: Session = Depends(get_db),
) -> ShopMemberListResponse:
    """List shop members; owner and manager."""
    return ShopService(db).list_members(shop_id=actor.shop_id)


@router.post(
    "/members",
    response_model=ShopMemberResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_shop_member(
    payload: ShopMemberCreateRequest,
    actor: AuthenticatedActor = Depends(require_actor_roles({"owner"})),
    db: Session = Depends(get_db),
) -> ShopMemberResponse:
    """Create a manager or staff account in this shop; owner only."""
    return ShopService(db).create_member(
        shop_id=actor.shop_id,
        actor_user_id=actor.user_id,
        payload=payload,
    )


@router.delete("/members/{member_id}", response_model=ShopMemberDeleteResponse)
def revoke_shop_member(
    member_id: str,
    actor: AuthenticatedActor = Depends(require_actor_roles({"owner"})),
    db: Session = Depends(get_db),
) -> ShopMemberDeleteResponse:
    """Revoke a member's access immediately; owner only."""
    return ShopService(db).revoke_member(
        shop_id=actor.shop_id,
        actor_user_id=actor.user_id,
        member_id=member_id,
    )
