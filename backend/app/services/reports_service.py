from datetime import UTC, date, datetime, timedelta

from sqlalchemy.orm import Session

from app.repositories.reports_repository import (
    REPORT_MODULES,
    get_daily_performance,
    get_reports_summary,
    get_top_products,
)
from app.schemas.reports import ReportsOverviewResponse


class ReportsService:
    def __init__(self, db: Session):
        self.db = db

    def get_overview(
        self,
        *,
        shop_id: str,
        period_days: int = 14,
        start: date | None = None,
        end: date | None = None,
        modules: list[str] | None = None,
    ) -> ReportsOverviewResponse:
        """Return cross-module business reports scoped to one tenant."""
        end_date = end or datetime.now(UTC).date()
        start_date = start or end_date - timedelta(days=period_days - 1)
        selected = modules or list(REPORT_MODULES)
        selected_set = set(selected)
        inclusive_days = (end_date - start_date).days + 1

        summary = get_reports_summary(
            self.db,
            shop_id=shop_id,
            start=start_date,
            end=end_date,
            modules=selected_set,
        )
        daily_performance = get_daily_performance(
            self.db,
            shop_id=shop_id,
            start=start_date,
            end=end_date,
            modules=selected_set,
        )
        top_products = (
            get_top_products(
                self.db,
                shop_id=shop_id,
                start=start_date,
                end=end_date,
            )
            if "sales" in selected_set
            else []
        )

        distribution_values = {
            "sales": summary["paid_revenue_paisa"],
            "inventory": summary["inventory_value_paisa"],
            "payroll": summary["payroll_committed_paisa"],
        }
        module_distribution = [
            {"module": module, "value_paisa": distribution_values[module]}
            for module in REPORT_MODULES
            if module in selected_set
        ]

        return ReportsOverviewResponse(
            period_days=inclusive_days,
            range_start=start_date,
            range_end=end_date,
            modules=selected,
            summary=summary,
            module_distribution=module_distribution,
            daily_performance=daily_performance,
            top_products=top_products,
        )
