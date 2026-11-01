export interface ReportsSummary {
  total_orders: number;
  paid_revenue_paisa: number;
  total_products: number;
  inventory_value_paisa: number;
  low_stock_products: number;
  total_staff: number;
  paid_payroll_entries: number;
  payroll_committed_paisa: number;
  payroll_paid_paisa: number;
}

export interface ReportsModuleDistributionPoint {
  module: string;
  value_paisa: number;
}

export interface ReportsDailyPerformancePoint {
  day: string;
  order_count: number;
  revenue_paisa: number;
  payroll_paid_paisa: number;
}

export interface ReportsTopProduct {
  product_id: string;
  product_name: string;
  product_sku: string;
  quantity: number;
  revenue_paisa: number;
}

export interface ReportsOverviewResponse {
  period_days: number;
  range_start: string;
  range_end: string;
  modules: string[];
  summary: ReportsSummary;
  module_distribution: ReportsModuleDistributionPoint[];
  daily_performance: ReportsDailyPerformancePoint[];
  top_products: ReportsTopProduct[];
}
