def format_number(value) -> str:
    try:
        return f"{float(value):,.2f}"
    except (ValueError, TypeError):
        return str(value)


def build_answer(tool: str, payload: dict) -> str:
    rows = payload.get("data", [])

    if not rows:
        return "No matching analytics records were returned."

    note = payload.get("note", "")

    if tool == "get_retail_kpis":
        row = rows[0]

        answer = (
            "### Retail KPI Summary\n\n"
            f"- Total orders: "
            f"{format_number(row.get('order_status.total_orders'))}\n"
            f"- Total order value: "
            f"{format_number(row.get('order_status.total_order_value'))}\n"
            f"- Average order value: "
            f"{format_number(row.get('order_status.average_order_value'))}"
        )

    elif tool == "get_top_products":
        lines = ["### Top Products by Sales Value", ""]

        for i, row in enumerate(rows, 1):
            name = row.get("top_products.product_name", "Unknown")
            sales = format_number(row.get("top_products.product_sales"))
            lines.append(f"{i}. {name} — {sales}")

        answer = "\n".join(lines)

    elif tool == "get_category_performance":
        lines = ["### Category Performance", ""]

        for i, row in enumerate(rows, 1):
            name = row.get("category_performance.category", "Unknown")
            sales = format_number(
                row.get("category_performance.category_sales")
            )
            lines.append(f"{i}. {name} — {sales}")

        answer = "\n".join(lines)

    elif tool == "get_store_performance":
        lines = ["### Store Performance", ""]

        for i, row in enumerate(rows, 1):
            name = row.get("store_performance.store_name", "Unknown")
            city = row.get("store_performance.city", "")
            value = format_number(
                row.get("store_performance.total_order_value")
            )
            lines.append(f"{i}. {name} ({city}) — {value}")

        answer = "\n".join(lines)

    elif tool == "get_customer_segments":
        lines = ["### Customer Segment Performance", ""]

        for row in rows:
            name = row.get(
                "customer_segment_analytics.customer_segment",
                "Unknown",
            )
            value = format_number(
                row.get("customer_segment_analytics.total_order_value")
            )
            lines.append(f"- {name}: {value}")

        answer = "\n".join(lines)

    elif tool == "get_order_status":
        lines = ["### Order Status Distribution", ""]

        for row in rows:
            status = row.get("order_status.status", "Unknown")
            count = format_number(row.get("order_status.total_orders"))
            lines.append(f"- {status}: {count} orders")

        answer = "\n".join(lines)

    elif tool == "get_monthly_sales":
        lines = ["### Monthly Order Value", ""]

        for row in rows:
            month = row.get("monthly_sales.month", "Unknown")
            value = format_number(
                row.get("monthly_sales.total_order_value")
            )
            lines.append(f"- {month}: {value}")

        answer = "\n".join(lines)

    else:
        return "Unsupported analytics tool."

    if note:
        answer += f"\n\n**Note:** {note}"

    return answer
