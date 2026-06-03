import csv
import io
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Literal

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from app.repositories.export_repository import (
    CSV_ROW_LIMIT,
    PDF_ROW_LIMIT,
    fetch_audit_rows,
    fetch_inventory_rows,
    fetch_payroll_rows,
    fetch_sales_rows,
)


ExportType = Literal["sales", "inventory", "payroll", "audit"]
ExportFormat = Literal["csv", "pdf"]

EXPORT_HEADERS: dict[str, list[str]] = {
    "sales": [
        "Order Code",
        "Created At",
        "Customer",
        "Status",
        "Payment Method",
        "Total (paisa)",
    ],
    "inventory": [
        "SKU",
        "Name",
        "Category",
        "Stock",
        "Reorder Level",
        "Unit Price (paisa)",
        "Active",
    ],
    "payroll": [
        "Employee Code",
        "Employee",
        "Period Start",
        "Period End",
        "Status",
        "Payment Method",
        "Gross (paisa)",
        "Bonus (paisa)",
        "Deductions (paisa)",
        "Net (paisa)",
    ],
    "audit": [
        "Created At",
        "Event",
        "Outcome",
        "Actor",
        "Entity Type",
        "Entity ID",
        "Metadata",
    ],
}

EXPORT_TITLES: dict[str, str] = {
    "sales": "Sales Report",
    "inventory": "Inventory Report",
    "payroll": "Payroll Report",
    "audit": "Audit Trail",
}


@dataclass(frozen=True)
class ExportResult:
    content: bytes
    media_type: str
    filename: str
    row_count: int
    truncated: bool


def _fetch_rows(
    db: Session,
    *,
    export_type: str,
    shop_id: str,
    start: date,
    end: date,
    limit: int,
) -> tuple[list[list[str]], bool]:
    if export_type == "sales":
        return fetch_sales_rows(
            db, shop_id=shop_id, start=start, end=end, limit=limit
        )
    if export_type == "inventory":
        return fetch_inventory_rows(db, shop_id=shop_id, limit=limit)
    if export_type == "payroll":
        return fetch_payroll_rows(
            db, shop_id=shop_id, start=start, end=end, limit=limit
        )
    return fetch_audit_rows(db, shop_id=shop_id, start=start, end=end, limit=limit)


def build_csv(headers: list[str], rows: list[list[str]]) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(headers)
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8-sig")


def build_pdf(
    *, title: str, period_label: str, headers: list[str], rows: list[list[str]]
) -> bytes:
    buffer = io.BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
        title=title,
    )
    styles = getSampleStyleSheet()
    story = [
        Paragraph(title, styles["Title"]),
        Paragraph(period_label, styles["Normal"]),
        Spacer(1, 6 * mm),
    ]

    table_data: list[list[str]] = [headers]
    for row in rows:
        table_data.append([str(cell)[:80] for cell in row])

    available_width = landscape(A4)[0] - 30 * mm
    column_width = available_width / max(len(headers), 1)
    table = Table(
        table_data,
        colWidths=[column_width] * len(headers),
        repeatRows=1,
    )
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F2937")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7),
                ("LEADING", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#9CA3AF")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                (
                    "ROWBACKGROUNDS",
                    (0, 1),
                    (-1, -1),
                    [colors.white, colors.HexColor("#F3F4F6")],
                ),
            ]
        )
    )
    story.append(table)
    document.build(story)
    return buffer.getvalue()


def export_report(
    db: Session,
    *,
    export_type: ExportType,
    export_format: ExportFormat,
    shop_id: str,
    start: date,
    end: date,
) -> ExportResult:
    limit = PDF_ROW_LIMIT if export_format == "pdf" else CSV_ROW_LIMIT
    rows, truncated = _fetch_rows(
        db,
        export_type=export_type,
        shop_id=shop_id,
        start=start,
        end=end,
        limit=limit,
    )
    headers = EXPORT_HEADERS[export_type]
    title = EXPORT_TITLES[export_type]

    if export_format == "csv":
        content = build_csv(headers, rows)
        media_type = "text/csv; charset=utf-8"
    else:
        if export_type == "inventory":
            period_label = f"Stock snapshot generated {datetime.now(UTC).isoformat()}"
        else:
            period_label = f"Period: {start.isoformat()} to {end.isoformat()}"
        content = build_pdf(
            title=title,
            period_label=period_label,
            headers=headers,
            rows=rows,
        )
        media_type = "application/pdf"

    filename = (
        f"produkan-{export_type}-{start.isoformat()}-{end.isoformat()}.{export_format}"
    )
    return ExportResult(
        content=content,
        media_type=media_type,
        filename=filename,
        row_count=len(rows),
        truncated=truncated,
    )
