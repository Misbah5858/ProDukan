from typing import Literal

from pydantic import BaseModel, EmailStr, Field, ValidationInfo, field_validator


class SignupStartRequest(BaseModel):
    owner_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator("owner_name")
    @classmethod
    def validate_owner_name(cls, value: str) -> str:
        normalized_value = " ".join(value.strip().split())
        if len(normalized_value) < 2:
            raise ValueError("must contain at least 2 non-space characters")
        return normalized_value

    @field_validator("email")
    @classmethod
    def normalize_owner_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()

    @field_validator("password")
    @classmethod
    def validate_owner_password_strength(cls, value: str) -> str:
        has_letter = any(char.isalpha() for char in value)
        has_digit = any(char.isdigit() for char in value)
        if not has_letter or not has_digit:
            raise ValueError("must include at least one letter and one number")
        if len(value.encode("utf-8")) > 72:
            raise ValueError("must be at most 72 bytes")
        return value


class SignupStartResponse(BaseModel):
    message: str


class SignupCompleteRequest(BaseModel):
    verification_token: str = Field(min_length=20)
    shop_name: str = Field(min_length=2, max_length=120)

    @field_validator("shop_name")
    @classmethod
    def validate_shop_name(cls, value: str) -> str:
        normalized_value = " ".join(value.strip().split())
        if len(normalized_value) < 2:
            raise ValueError("must contain at least 2 non-space characters")
        return normalized_value


class LoginRequest(BaseModel):
    shop_slug: str = Field(min_length=3, max_length=63)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator("shop_slug")
    @classmethod
    def normalize_slug(cls, value: str) -> str:
        return value.strip().lower()

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=8, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, value: str, info: ValidationInfo) -> str:
        has_letter = any(char.isalpha() for char in value)
        has_digit = any(char.isdigit() for char in value)
        if not has_letter or not has_digit:
            raise ValueError("must include at least one letter and one number")
        if len(value.encode("utf-8")) > 72:
            raise ValueError("must be at most 72 bytes")
        if info.data.get("current_password") == value:
            raise ValueError("must differ from the current password")
        return value


class ShopResponse(BaseModel):
    id: str
    name: str
    slug: str


class AuthUserResponse(BaseModel):
    id: str
    shop_id: str
    full_name: str
    email: EmailStr
    role: str


class UserProfileResponse(BaseModel):
    id: str
    shop_id: str
    full_name: str
    email: EmailStr
    role: str
    phone: str | None
    bio: str | None
    is_active: bool
    email_verified: bool


class UserProfileUpdateRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    phone: str | None = Field(default=None, max_length=30)
    bio: str | None = Field(default=None, max_length=280)

    @field_validator("full_name")
    @classmethod
    def normalize_full_name(cls, value: str) -> str:
        normalized_value = " ".join(value.strip().split())
        if len(normalized_value) < 2:
            raise ValueError("must contain at least 2 non-space characters")
        return normalized_value

    @field_validator("phone", "bio")
    @classmethod
    def normalize_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized_value = " ".join(value.strip().split())
        return normalized_value or None


class AuthResponse(BaseModel):
    shop: ShopResponse
    user: AuthUserResponse
    auth_method: Literal["password", "google"] = "password"


class GoogleAuthUrlResponse(BaseModel):
    url: str


class GoogleLoginRequest(BaseModel):
    code: str = Field(min_length=10)
    state: str = Field(min_length=10)
    shop_slug: str = Field(min_length=3, max_length=63)

    @field_validator("shop_slug")
    @classmethod
    def normalize_shop_slug(cls, value: str) -> str:
        return value.strip().lower()


class GoogleSignupRequest(BaseModel):
    code: str = Field(min_length=10)
    state: str = Field(min_length=10)
    shop_name: str = Field(min_length=2, max_length=120)

    @field_validator("shop_name")
    @classmethod
    def normalize_shop_name(cls, value: str) -> str:
        normalized_value = " ".join(value.strip().split())
        if len(normalized_value) < 2:
            raise ValueError("must contain at least 2 non-space characters")
        return normalized_value
