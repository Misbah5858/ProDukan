export interface InventoryItem {
  id: string;
  shop_id: string;
  name: string;
  sku: string;
  category: string;
  unit_price_paisa: number;
  stock_quantity: number;
  reorder_level: number;
  is_active: boolean;
}

export interface InventorySummary {
  total_products: number;
  active_products: number;
  low_stock_products: number;
  inventory_value_paisa: number;
}

export interface InventoryCategoryBreakdownPoint {
  category: string;
  product_count: number;
  inventory_value_paisa: number;
}

export interface InventoryStockBucketPoint {
  label: string;
  product_count: number;
}

export interface InventoryRecentActivityPoint {
  day: string;
  items_added: number;
}

export interface InventoryOverviewResponse {
  summary: InventorySummary;
  category_breakdown: InventoryCategoryBreakdownPoint[];
  stock_level_buckets: InventoryStockBucketPoint[];
  recent_activity: InventoryRecentActivityPoint[];
  recent_items: InventoryItem[];
}

export interface InventoryItemListResponse {
  items: InventoryItem[];
  total: number;
  limit: number;
  offset: number;
}

export interface InventoryItemListQuery {
  limit?: number;
  offset?: number;
  q?: string;
  category?: string;
  status?: "all" | "active" | "inactive";
  sort?: string;
}

export interface InventoryItemCreatePayload {
  name: string;
  sku: string;
  category: string;
  unit_price_paisa: number;
  stock_quantity: number;
  reorder_level: number;
  is_active: boolean;
}

export interface InventoryItemUpdatePayload {
  name: string;
  sku: string;
  category: string;
  unit_price_paisa: number;
  reorder_level: number;
  is_active: boolean;
}

export interface StockAdjustmentPayload {
  delta: number;
  reason: string;
  reference_type?: string;
  reference_id?: string;
}

export interface StockEntry {
  id: string;
  item_id: string;
  delta: number;
  reason: string;
  reference_type: string | null;
  reference_id: string | null;
  created_by: string | null;
  created_at: string;
}

export interface StockAdjustmentResponse {
  item: InventoryItem;
  entry: StockEntry;
}

export interface StockMovementListResponse {
  entries: StockEntry[];
}

export interface InventoryItemDeleteResponse {
  deleted_item_id: string;
}

export interface InventoryDummyDataPayload {
  count: number;
}

export interface InventoryDummyDataResponse {
  created_items: number;
}
