from datetime import date

from pydantic import BaseModel


class ReportsSummaryResponse(BaseModel):
    total_orders: int
    paid_revenue_paisa: int
    total_products: int
    inventory_value_paisa: int
    low_stock_products: int
    total_staff: int
    paid_payroll_entries: int
    payroll_committed_paisa: int
    payroll_paid_paisa: int


class ReportsModuleDistributionPoint(BaseModel):
    module: str
    value_paisa: int


class ReportsDailyPerformancePoint(BaseModel):
    day: str
    order_count: int
    revenue_paisa: int
    payroll_paid_paisa: int


class ReportsTopProductPoint(BaseModel):
    product_id: str
    product_name: str
    product_sku: str
    quantity: int
    revenue_paisa: int


class ReportsOverviewResponse(BaseModel):
    period_days: int
    range_start: date
    range_end: date
    modules: list[str]
    summary: ReportsSummaryResponse
    module_distribution: list[ReportsModuleDistributionPoint]
    daily_performance: list[ReportsDailyPerformancePoint]
    top_products: list[ReportsTopProductPoint]
