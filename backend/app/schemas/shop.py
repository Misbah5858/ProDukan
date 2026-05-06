from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator


ShopMemberRole = Literal["manager", "staff"]
MemberRole = Literal["owner", "manager", "staff"]


class ShopProfileResponse(BaseModel):
    id: str
    name: str
    slug: str
    address: str | None
    contact_email: str | None
    contact_phone: str | None


class ShopProfileUpdateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    address: str | None = Field(default=None, max_length=200)
    contact_email: str | None = Field(default=None, max_length=255)
    contact_phone: str | None = Field(default=None, max_length=30)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        normalized_value = " ".join(value.strip().split())
        if len(normalized_value) < 2:
            raise ValueError("must contain at least 2 non-space characters")
        return normalized_value

    @field_validator("address", "contact_email", "contact_phone")
    @classmethod
    def normalize_optional_fields(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized_value = " ".join(value.strip().split())
        return normalized_value or None


class ShopMemberCreateRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=8, max_length=72)
    role: ShopMemberRole

    @field_validator("full_name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        normalized_value = " ".join(value.strip().split())
        if len(normalized_value) < 2:
            raise ValueError("must contain at least 2 non-space characters")
        return normalized_value

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        normalized_value = value.strip().lower()
        if "@" not in normalized_value or normalized_value.startswith("@"):
            raise ValueError("must be a valid email address")
        return normalized_value

    @field_validator("password")
    @classmethod
    def check_password_bytes(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("must be at most 72 bytes")
        return value


class ShopMemberResponse(BaseModel):
    id: str
    full_name: str
    email: str
    role: MemberRole
    is_active: bool
    created_at: datetime


class ShopMemberListResponse(BaseModel):
    items: list[ShopMemberResponse]


class ShopMemberDeleteResponse(BaseModel):
    removed_member_id: str
