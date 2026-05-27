"""Notification email templates. Keep copy short and free of secrets."""


def payroll_processed(
    *, employee_name: str, role_title: str, net_salary_paisa: int, period_label: str
) -> tuple[str, str]:
    net_salary = f"{net_salary_paisa / 100:,.2f}"
    subject = f"Payroll processed for {period_label}"
    body = (
        f"<p>Payroll for <strong>{employee_name}</strong> ({role_title}) "
        f"was processed for {period_label}.</p>"
        f"<p>Net salary: PKR {net_salary}</p>"
        "<p>Open ProDukan to review the payroll record.</p>"
    )
    return subject, body


def low_stock(
    *, item_name: str, sku: str, stock_quantity: int, reorder_level: int
) -> tuple[str, str]:
    subject = f"Low stock: {item_name}"
    body = (
        f"<p><strong>{item_name}</strong> ({sku}) is at or below its reorder level.</p>"
        f"<p>On hand: {stock_quantity}. Reorder level: {reorder_level}.</p>"
        "<p>Restock from the ProDukan inventory page.</p>"
    )
    return subject, body


def order_cancelled(
    *, order_code: str, customer_name: str, total_amount_paisa: int
) -> tuple[str, str]:
    total = f"{total_amount_paisa / 100:,.2f}"
    subject = f"Order {order_code} cancelled"
    body = (
        f"<p>Order <strong>{order_code}</strong> for {customer_name} was cancelled.</p>"
        f"<p>Total: PKR {total}. Stock has been restored.</p>"
    )
    return subject, body
