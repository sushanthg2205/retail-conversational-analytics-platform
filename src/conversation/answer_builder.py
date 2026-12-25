from datetime import datetime
import math


def _indian_grouping(number: str) -> str:
    """Apply Indian digit grouping to an integer string."""
    if len(number) <= 3:
        return number

    last_three = number[-3:]
    remaining = number[:-3]

    groups = []

    while remaining:
        groups.append(remaining[-2:])
        remaining = remaining[:-2]

    return ",".join(reversed(groups)) + "," + last_three


def _to_float(value) -> float:
    """Convert a value to float safely."""
    try:
        number = float(value)
        return number if math.isfinite(number) else 0.0
    except (ValueError, TypeError, OverflowError):
        return 0.0


def format_number(value) -> str:
    """Format a number using Indian digit grouping."""
    number = _to_float(value)
    absolute_value = f"{abs(number):.2f}"

    integer_part, decimal_part = absolute_value.split(".")

    formatted_integer = _indian_grouping(integer_part)

    sign = "-" if number < 0 else ""

    return f"{sign}{formatted_integer}.{decimal_part}"


def format_currency(value) -> str:
    """Format a monetary value in Indian rupees."""
    return f"₹{format_number(value)}"


def format_count(value) -> str:
    """Format an order count without unnecessary decimal places."""
    number = _to_float(value)
    return _indian_grouping(str(int(number)))


def format_month(value) -> str:
    """Convert an ISO date or timestamp into Month Year."""
    if value is None:
        return "Unknown"

    text = str(value).strip()

    if not text:
        return "Unknown"

    try:
        normalized = text.replace("Z", "+00:00")
        parsed = datetime.fromisoformat(normalized)
        return parsed.strftime("%B %Y")
    except ValueError:
        return text


def build_answer(tool: str, payload: dict) -> str:
    """Build readable answers from analytics tool results."""

    if not isinstance(payload, dict):
        return "No matching analytics records were returned."

    rows = payload.get("data", [])

    if not isinstance(rows, list) or not rows:
        return "No matching analytics records were returned."

    note = payload.get("note", "")

    if tool == "get_retail_kpis":
        row = rows[0]

        answer = (
            "### Retail KPI Summary\n\n"
            f"- Total orders: "
            f"{format_count(row.get('order_status.total_orders'))}\n"
            f"- Total order value: "
            f"{format_currency(row.get('order_status.total_order_value'))}\n"
            f"- Average order value: "
            f"{format_currency(row.get('order_status.average_order_value'))}"
        )

    elif tool == "get_top_products":
        lines = ["### Top Products by Sales Value", ""]

        for i, row in enumerate(rows, 1):
            name = row.get("top_products.product_name", "Unknown")
            sales = format_currency(
                row.get("top_products.product_sales")
            )
            lines.append(f"{i}. {name} — {sales}")

        answer = "\n".join(lines)

    elif tool == "get_category_performance":
        lines = ["### Category Performance", ""]

        for i, row in enumerate(rows, 1):
            name = row.get("category_performance.category", "Unknown")
            sales = format_currency(
                row.get("category_performance.category_sales")
            )
            lines.append(f"{i}. {name} — {sales}")

        answer = "\n".join(lines)

    elif tool == "get_store_performance":
        lines = ["### Store Performance", ""]

        for i, row in enumerate(rows, 1):
            name = row.get("store_performance.store_name", "Unknown")
            city = row.get("store_performance.city", "")

            value = format_currency(
                row.get("store_performance.total_order_value")
            )

            location = f" ({city})" if city else ""

            lines.append(f"{i}. {name}{location} — {value}")

        answer = "\n".join(lines)

    elif tool == "get_customer_segments":
        lines = ["### Customer Segment Performance", ""]

        for row in rows:
            name = row.get(
                "customer_segment_analytics.customer_segment",
                "Unknown",
            )

            value = format_currency(
                row.get(
                    "customer_segment_analytics.total_order_value"
                )
            )

            lines.append(f"- {name}: {value}")

        answer = "\n".join(lines)

    elif tool == "get_order_status":
        lines = ["### Order Status Distribution", ""]

        for row in rows:
            status = row.get("order_status.status", "Unknown")

            count = format_count(
                row.get("order_status.total_orders")
            )

            lines.append(f"- {status}: {count} orders")

        answer = "\n".join(lines)

    elif tool == "get_monthly_sales":
        lines = ["### Monthly Order Value", ""]

        for row in rows:
            month = format_month(
                row.get("monthly_sales.month")
            )

            value = format_currency(
                row.get("monthly_sales.total_order_value")
            )

            lines.append(f"- {month}: {value}")

        answer = "\n".join(lines)

    else:
        return "Unsupported analytics tool."

    if note:
        answer += f"\n\n**Note:** {note}"

    return answer
