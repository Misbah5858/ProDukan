import { requestJson } from "@/lib/api-client";
import type {
  InventoryDummyDataPayload,
  InventoryDummyDataResponse,
  InventoryItem,
  InventoryItemCreatePayload,
  InventoryItemDeleteResponse,
  InventoryItemListQuery,
  InventoryItemListResponse,
  InventoryItemUpdatePayload,
  InventoryOverviewResponse,
  StockAdjustmentPayload,
  StockAdjustmentResponse,
  StockMovementListResponse,
} from "@/types/inventory";

export function fetchInventoryOverviewRequest(): Promise<InventoryOverviewResponse> {
  return requestJson<InventoryOverviewResponse>("/inventory/overview", {
    method: "GET",
  });
}

export function listInventoryItemsRequest(
  query: number | InventoryItemListQuery = 20,
): Promise<InventoryItemListResponse> {
  const normalizedQuery: InventoryItemListQuery =
    typeof query === "number" ? { limit: query } : query;
  const params = new URLSearchParams();
  params.set("limit", String(normalizedQuery.limit ?? 20));
  params.set("offset", String(normalizedQuery.offset ?? 0));
  if (normalizedQuery.q) {
    params.set("q", normalizedQuery.q);
  }
  if (normalizedQuery.category) {
    params.set("category", normalizedQuery.category);
  }
  if (normalizedQuery.status && normalizedQuery.status !== "all") {
    params.set("status", normalizedQuery.status);
  }
  if (normalizedQuery.sort) {
    params.set("sort", normalizedQuery.sort);
  }

  return requestJson<InventoryItemListResponse>(
    `/inventory/items?${params.toString()}`,
    {
      method: "GET",
    },
  );
}

export function createInventoryItemRequest(
  payload: InventoryItemCreatePayload,
): Promise<InventoryItem> {
  return requestJson<InventoryItem>("/inventory/items", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateInventoryItemRequest(
  itemId: string,
  payload: InventoryItemUpdatePayload,
): Promise<InventoryItem> {
  return requestJson<InventoryItem>(
    `/inventory/items/${encodeURIComponent(itemId)}`,
    {
      method: "PUT",
      body: JSON.stringify(payload),
    },
  );
}

export function deleteInventoryItemRequest(
  itemId: string,
): Promise<InventoryItemDeleteResponse> {
  return requestJson<InventoryItemDeleteResponse>(
    `/inventory/items/${encodeURIComponent(itemId)}`,
    {
      method: "DELETE",
    },
  );
}

export function adjustInventoryStockRequest(
  itemId: string,
  payload: StockAdjustmentPayload,
): Promise<StockAdjustmentResponse> {
  return requestJson<StockAdjustmentResponse>(
    `/inventory/items/${encodeURIComponent(itemId)}/adjust`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
  );
}

export function listInventoryMovementsRequest(
  itemId: string,
  limit = 50,
): Promise<StockMovementListResponse> {
  return requestJson<StockMovementListResponse>(
    `/inventory/items/${encodeURIComponent(itemId)}/movements?limit=${limit}`,
    {
      method: "GET",
    },
  );
}

export function createInventoryDummyDataRequest(
  payload: InventoryDummyDataPayload,
): Promise<InventoryDummyDataResponse> {
  return requestJson<InventoryDummyDataResponse>(
    "/inventory/items/dummy-data",
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
  );
}
