export type SalesOrderStatus = "paid" | "pending" | "cancelled";
export type SalesPaymentMethod = "cash" | "card" | "bank_transfer" | "wallet";

export interface SalesOrderItem {
  product_id: string;
  product_name: string;
  product_sku: string;
  quantity: number;
  unit_price_paisa: number;
  line_total_paisa: number;
}

export interface SalesOrder {
  id: string;
  shop_id: string;
  order_code: string;
  customer_name: string;
  status: SalesOrderStatus;
  payment_method: SalesPaymentMethod;
  total_amount_paisa: number;
  items: SalesOrderItem[];
}

export interface SalesSummary {
  total_orders: number;
  paid_orders: number;
  pending_orders: number;
  cancelled_orders: number;
  revenue_paisa: number;
}

export interface SalesStatusBreakdownPoint {
  status: SalesOrderStatus;
  order_count: number;
}

export interface SalesPaymentMethodBreakdownPoint {
  payment_method: SalesPaymentMethod;
  order_count: number;
}

export interface SalesDailyRevenuePoint {
  day: string;
  revenue_paisa: number;
}

export interface SalesOverviewResponse {
  summary: SalesSummary;
  status_breakdown: SalesStatusBreakdownPoint[];
  payment_method_breakdown: SalesPaymentMethodBreakdownPoint[];
  daily_revenue: SalesDailyRevenuePoint[];
  recent_orders: SalesOrder[];
}

export interface SalesOrderListResponse {
  items: SalesOrder[];
  total: number;
  limit: number;
  offset: number;
}

export interface SalesOrderItemCreatePayload {
  product_id: string;
  quantity: number;
}

export interface SalesOrderCreatePayload {
  order_code?: string;
  customer_name: string;
  status: SalesOrderStatus;
  payment_method: SalesPaymentMethod;
  items: SalesOrderItemCreatePayload[];
}
