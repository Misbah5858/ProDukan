from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator


PayrollPaymentStatus = Literal["paid", "scheduled", "on_hold"]
PayrollPaymentMethod = Literal["bank_transfer", "cash", "wallet"]


class EmployeeCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    role_title: str = Field(min_length=2, max_length=80)
    phone: str | None = Field(default=None, max_length=30)
    code: str | None = Field(default=None, min_length=2, max_length=40)

    @field_validator("name", "role_title")
    @classmethod
    def normalize_text_fields(cls, value: str) -> str:
        normalized_value = " ".join(value.strip().split())
        if len(normalized_value) < 2:
            raise ValueError("must contain at least 2 non-space characters")
        return normalized_value

    @field_validator("phone")
    @classmethod
    def normalize_phone(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized_value = " ".join(value.strip().split())
        return normalized_value or None

    @field_validator("code")
    @classmethod
    def normalize_code(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized_value = "-".join(value.strip().upper().split())
        if len(normalized_value) < 2:
            raise ValueError("must contain at least 2 non-space characters")
        return normalized_value


class EmployeeUpdateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    role_title: str = Field(min_length=2, max_length=80)
    phone: str | None = Field(default=None, max_length=30)
    is_active: bool = True

    @field_validator("name", "role_title")
    @classmethod
    def normalize_text_fields(cls, value: str) -> str:
        normalized_value = " ".join(value.strip().split())
        if len(normalized_value) < 2:
            raise ValueError("must contain at least 2 non-space characters")
        return normalized_value

    @field_validator("phone")
    @classmethod
    def normalize_phone(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized_value = " ".join(value.strip().split())
        return normalized_value or None


class EmployeeResponse(BaseModel):
    id: str
    shop_id: str
    code: str
    name: str
    role_title: str
    phone: str | None
    is_active: bool


class EmployeeListResponse(BaseModel):
    items: list[EmployeeResponse]


class EmployeeDeleteResponse(BaseModel):
    deleted_employee_id: str


class PayrollEntryCreateRequest(BaseModel):
    employee_id: str = Field(min_length=1, max_length=36)
    period_start: date
    period_end: date
    payment_status: PayrollPaymentStatus = "scheduled"
    payment_method: PayrollPaymentMethod = "bank_transfer"
    gross_salary_paisa: int = Field(ge=0)
    bonus_paisa: int = Field(default=0, ge=0)
    deductions_paisa: int = Field(default=0, ge=0)
    payout_date: date | None = None

    @field_validator("period_end")
    @classmethod
    def validate_period_end(cls, value: date, info) -> date:
        period_start = info.data.get("period_start")
        if period_start is not None and value < period_start:
            raise ValueError("must be on or after period_start")
        return value


class PayrollDummyDataRequest(BaseModel):
    count: int = Field(default=20, ge=1, le=100)


class PayrollDummyDataResponse(BaseModel):
    created_entries: int


class PayrollEntryResponse(BaseModel):
    id: str
    shop_id: str
    employee_id: str
    employee_code: str
    employee_name: str
    role_title: str
    period_start: date
    period_end: date
    cycle_label: str
    payment_status: PayrollPaymentStatus
    payment_method: PayrollPaymentMethod
    gross_salary_paisa: int
    bonus_paisa: int
    deductions_paisa: int
    net_salary_paisa: int
    payout_date: date | None


class PayrollEntryListResponse(BaseModel):
    items: list[PayrollEntryResponse]
    total: int
    limit: int
    offset: int


class PayrollSummaryResponse(BaseModel):
    total_staff: int
    total_entries: int
    paid_entries: int
    scheduled_entries: int
    on_hold_entries: int
    total_committed_paisa: int
    total_paid_paisa: int


class PayrollStatusBreakdownPoint(BaseModel):
    payment_status: PayrollPaymentStatus
    entry_count: int


class PayrollMethodBreakdownPoint(BaseModel):
    payment_method: PayrollPaymentMethod
    entry_count: int


class PayrollCyclePayoutPoint(BaseModel):
    cycle_label: str
    total_net_paisa: int
    entry_count: int


class PayrollOverviewResponse(BaseModel):
    summary: PayrollSummaryResponse
    status_breakdown: list[PayrollStatusBreakdownPoint]
    payment_method_breakdown: list[PayrollMethodBreakdownPoint]
    cycle_payouts: list[PayrollCyclePayoutPoint]
    recent_entries: list[PayrollEntryResponse]
