from datetime import datetime

from pydantic import BaseModel, Field, field_validator, model_validator


class InventoryItemCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    sku: str = Field(min_length=2, max_length=64)
    category: str = Field(min_length=2, max_length=80)
    unit_price_paisa: int = Field(ge=0)
    stock_quantity: int = Field(ge=0)
    reorder_level: int = Field(ge=0)
    is_active: bool = True

    @field_validator("name", "category")
    @classmethod
    def normalize_name_fields(cls, value: str) -> str:
        normalized_value = " ".join(value.strip().split())
        if len(normalized_value) < 2:
            raise ValueError("must contain at least 2 non-space characters")
        return normalized_value

    @field_validator("sku")
    @classmethod
    def normalize_sku(cls, value: str) -> str:
        normalized_value = "-".join(value.strip().upper().split())
        if len(normalized_value) < 2:
            raise ValueError("must contain at least 2 non-space characters")
        return normalized_value


class InventoryItemUpdateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    sku: str = Field(min_length=2, max_length=64)
    category: str = Field(min_length=2, max_length=80)
    unit_price_paisa: int = Field(ge=0)
    # Accepted for compatibility; a different value is rejected, stock moves
    # through POST /items/{id}/adjust.
    stock_quantity: int | None = Field(default=None, ge=0)
    reorder_level: int = Field(ge=0)
    is_active: bool = True

    @field_validator("name", "category")
    @classmethod
    def normalize_name_fields(cls, value: str) -> str:
        normalized_value = " ".join(value.strip().split())
        if len(normalized_value) < 2:
            raise ValueError("must contain at least 2 non-space characters")
        return normalized_value

    @field_validator("sku")
    @classmethod
    def normalize_sku(cls, value: str) -> str:
        normalized_value = "-".join(value.strip().upper().split())
        if len(normalized_value) < 2:
            raise ValueError("must contain at least 2 non-space characters")
        return normalized_value


class InventoryItemResponse(BaseModel):
    id: str
    shop_id: str
    name: str
    sku: str
    category: str
    unit_price_paisa: int
    stock_quantity: int
    reorder_level: int
    is_active: bool


class InventoryItemListResponse(BaseModel):
    items: list[InventoryItemResponse]
    total: int
    limit: int
    offset: int


class InventoryItemDeleteResponse(BaseModel):
    deleted_item_id: str


class InventoryDummyDataRequest(BaseModel):
    count: int = Field(default=20, ge=1, le=100)


class InventoryDummyDataResponse(BaseModel):
    created_items: int


class InventorySummaryResponse(BaseModel):
    total_products: int
    active_products: int
    low_stock_products: int
    inventory_value_paisa: int


class InventoryCategoryBreakdownPoint(BaseModel):
    category: str
    product_count: int
    inventory_value_paisa: int


class InventoryStockBucketPoint(BaseModel):
    label: str
    product_count: int


class InventoryRecentActivityPoint(BaseModel):
    day: str
    items_added: int


class InventoryOverviewResponse(BaseModel):
    summary: InventorySummaryResponse
    category_breakdown: list[InventoryCategoryBreakdownPoint]
    stock_level_buckets: list[InventoryStockBucketPoint]
    recent_activity: list[InventoryRecentActivityPoint]
    recent_items: list[InventoryItemResponse]


class StockAdjustmentRequest(BaseModel):
    delta: int = Field(ge=-1_000_000, le=1_000_000)
    reason: str = Field(min_length=2, max_length=40)
    reference_type: str | None = Field(default=None, max_length=40)
    reference_id: str | None = Field(default=None, max_length=64)

    @field_validator("delta")
    @classmethod
    def delta_must_not_be_zero(cls, value: int) -> int:
        if value == 0:
            raise ValueError("must not be zero")
        return value

    @field_validator("reason")
    @classmethod
    def normalize_reason(cls, value: str) -> str:
        normalized_value = " ".join(value.strip().split())
        if len(normalized_value) < 2:
            raise ValueError("must contain at least 2 non-space characters")
        return normalized_value

    @model_validator(mode="after")
    def reference_fields_together(self) -> "StockAdjustmentRequest":
        if (self.reference_type is None) != (self.reference_id is None):
            raise ValueError(
                "reference_type and reference_id must be provided together"
            )
        return self


class StockEntryResponse(BaseModel):
    id: str
    item_id: str
    delta: int
    reason: str
    reference_type: str | None
    reference_id: str | None
    created_by: str | None
    created_at: datetime


class StockAdjustmentResponse(BaseModel):
    item: InventoryItemResponse
    entry: StockEntryResponse


class StockMovementListResponse(BaseModel):
    entries: list[StockEntryResponse]
