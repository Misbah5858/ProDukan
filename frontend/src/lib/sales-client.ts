import { requestJson } from "@/lib/api-client";
import type {
  SalesOrder,
  SalesOrderCreatePayload,
  SalesOrderListResponse,
  SalesOrderStatus,
  SalesOverviewResponse,
} from "@/types/sales";

export function fetchSalesOverviewRequest(): Promise<SalesOverviewResponse> {
  return requestJson<SalesOverviewResponse>("/sales/overview", {
    method: "GET",
  });
}

export function listSalesOrdersRequest(
  limit = 20,
  offset = 0,
): Promise<SalesOrderListResponse> {
  return requestJson<SalesOrderListResponse>(
    `/sales/orders?limit=${limit}&offset=${offset}`,
    {
      method: "GET",
    },
  );
}

export function createSalesOrderRequest(
  payload: SalesOrderCreatePayload,
): Promise<SalesOrder> {
  return requestJson<SalesOrder>("/sales/orders", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateSalesOrderStatusRequest(
  orderId: string,
  status: SalesOrderStatus,
): Promise<SalesOrder> {
  return requestJson<SalesOrder>(
    `/sales/orders/${encodeURIComponent(orderId)}/status`,
    {
      method: "PATCH",
      body: JSON.stringify({ status }),
    },
  );
}
