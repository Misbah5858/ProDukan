from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event, record_failed_audit_event
from app.core.security import hash_password
from app.repositories.auth_repository import (
    bump_user_token_version,
    create_shop_user,
    get_shop_by_id,
    get_user_by_email,
    get_user_by_id_and_shop,
    list_shop_members,
    revoke_all_refresh_tokens,
)
from app.schemas.shop import (
    ShopMemberCreateRequest,
    ShopMemberDeleteResponse,
    ShopMemberListResponse,
    ShopMemberResponse,
    ShopProfileResponse,
    ShopProfileUpdateRequest,
)


class ShopService:
    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def _to_member_response(user) -> ShopMemberResponse:
        return ShopMemberResponse(
            id=user.id,
            full_name=user.full_name,
            email=user.email,
            role=user.role,
            is_active=user.is_active,
            created_at=user.created_at,
        )

    @staticmethod
    def _get_shop_or_404(db: Session, shop_id: str):
        shop = get_shop_by_id(db, shop_id)
        if shop is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Shop was not found",
            )
        return shop

    def get_profile(self, *, shop_id: str) -> ShopProfileResponse:
        shop = self._get_shop_or_404(self.db, shop_id)
        return ShopProfileResponse(
            id=shop.id,
            name=shop.name,
            slug=shop.slug,
            address=shop.address,
            contact_email=shop.contact_email,
            contact_phone=shop.contact_phone,
        )

    def update_profile(
        self,
        *,
        shop_id: str,
        actor_user_id: str | None,
        payload: ShopProfileUpdateRequest,
    ) -> ShopProfileResponse:
        shop = self._get_shop_or_404(self.db, shop_id)
        shop.name = payload.name
        shop.address = payload.address
        shop.contact_email = payload.contact_email
        shop.contact_phone = payload.contact_phone
        record_audit_event(
            self.db,
            event_type="shop.profile_update",
            outcome="success",
            shop_id=shop_id,
            actor_user_id=actor_user_id,
            metadata={"name": shop.name},
        )
        self.db.commit()
        self.db.refresh(shop)
        return self.get_profile(shop_id=shop_id)

    def list_members(self, *, shop_id: str) -> ShopMemberListResponse:
        members = list_shop_members(self.db, shop_id=shop_id)
        return ShopMemberListResponse(
            items=[self._to_member_response(member) for member in members]
        )

    def create_member(
        self,
        *,
        shop_id: str,
        actor_user_id: str | None,
        payload: ShopMemberCreateRequest,
    ) -> ShopMemberResponse:
        if get_user_by_email(self.db, payload.email):
            record_failed_audit_event(
                event_type="shop.member_create",
                outcome="conflict",
                shop_id=shop_id,
                actor_user_id=actor_user_id,
                metadata={"email": payload.email},
            )
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists",
            )

        try:
            member = create_shop_user(
                self.db,
                shop_id=shop_id,
                full_name=payload.full_name,
                email=payload.email,
                password_hash=hash_password(payload.password),
                role=payload.role,
            )
            record_audit_event(
                self.db,
                event_type="shop.member_create",
                outcome="success",
                shop_id=shop_id,
                actor_user_id=actor_user_id,
                metadata={"member_id": member.id, "role": member.role},
            )
            self.db.commit()
            self.db.refresh(member)
        except IntegrityError as error:
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists",
            ) from error

        return self._to_member_response(member)

    def revoke_member(
        self,
        *,
        shop_id: str,
        actor_user_id: str | None,
        member_id: str,
    ) -> ShopMemberDeleteResponse:
        member = get_user_by_id_and_shop(self.db, member_id, shop_id)
        if member is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Member was not found",
            )
        if member.role == "owner":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="The shop owner cannot be removed",
            )
        if member.id == actor_user_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="You cannot remove your own access",
            )

        member.is_active = False
        bump_user_token_version(self.db, member.id)
        revoke_all_refresh_tokens(self.db, member.id)
        record_audit_event(
            self.db,
            event_type="shop.member_revoke",
            outcome="success",
            shop_id=shop_id,
            actor_user_id=actor_user_id,
            metadata={"member_id": member.id, "role": member.role},
        )
        self.db.commit()
        return ShopMemberDeleteResponse(removed_member_id=member.id)
