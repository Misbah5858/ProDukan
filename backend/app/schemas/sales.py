from typing import Literal

from pydantic import BaseModel, Field, field_validator


SalesOrderStatus = Literal["paid", "pending", "cancelled"]
SalesPaymentMethod = Literal["cash", "card", "bank_transfer", "wallet"]


class SalesOrderItemCreateRequest(BaseModel):
    product_id: str = Field(min_length=1, max_length=36)
    quantity: int = Field(ge=1, le=10_000)


class SalesOrderCreateRequest(BaseModel):
    order_code: str | None = Field(default=None, min_length=3, max_length=40)
    customer_name: str = Field(min_length=2, max_length=120)
    status: SalesOrderStatus = "pending"
    payment_method: SalesPaymentMethod = "cash"
    items: list[SalesOrderItemCreateRequest] = Field(
        min_length=1, max_length=50
    )

    @field_validator("order_code")
    @classmethod
    def normalize_order_code(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized_value = "-".join(value.strip().upper().split())
        if len(normalized_value) < 3:
            raise ValueError("must contain at least 3 non-space characters")
        return normalized_value

    @field_validator("items")
    @classmethod
    def unique_product_ids(
        cls, value: list[SalesOrderItemCreateRequest]
    ) -> list[SalesOrderItemCreateRequest]:
        product_ids = [item.product_id for item in value]
        if len(product_ids) != len(set(product_ids)):
            raise ValueError("each product may appear only once")
        return value

    @field_validator("customer_name")
    @classmethod
    def normalize_customer_name(cls, value: str) -> str:
        normalized_value = " ".join(value.strip().split())
        if len(normalized_value) < 2:
            raise ValueError("must contain at least 2 non-space characters")
        return normalized_value


class SalesOrderStatusUpdateRequest(BaseModel):
    status: SalesOrderStatus


class SalesDummyDataRequest(BaseModel):
    count: int = Field(default=20, ge=1, le=100)


class SalesDummyDataResponse(BaseModel):
    created_orders: int


class SalesOrderItemResponse(BaseModel):
    product_id: str
    product_name: str
    product_sku: str
    quantity: int
    unit_price_paisa: int
    line_total_paisa: int


class SalesOrderResponse(BaseModel):
    id: str
    shop_id: str
    order_code: str
    customer_name: str
    status: SalesOrderStatus
    payment_method: SalesPaymentMethod
    total_amount_paisa: int
    items: list[SalesOrderItemResponse] = []


class SalesOrderListResponse(BaseModel):
    items: list[SalesOrderResponse]
    total: int
    limit: int
    offset: int


class SalesSummaryResponse(BaseModel):
    total_orders: int
    paid_orders: int
    pending_orders: int
    cancelled_orders: int
    revenue_paisa: int


class SalesStatusBreakdownPoint(BaseModel):
    status: SalesOrderStatus
    order_count: int


class SalesPaymentMethodBreakdownPoint(BaseModel):
    payment_method: SalesPaymentMethod
    order_count: int


class SalesDailyRevenuePoint(BaseModel):
    day: str
    revenue_paisa: int


class SalesOverviewResponse(BaseModel):
    summary: SalesSummaryResponse
    status_breakdown: list[SalesStatusBreakdownPoint]
    payment_method_breakdown: list[SalesPaymentMethodBreakdownPoint]
    daily_revenue: list[SalesDailyRevenuePoint]
    recent_orders: list[SalesOrderResponse]
