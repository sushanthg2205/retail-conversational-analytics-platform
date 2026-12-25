import re
from dataclasses import dataclass, field


@dataclass
class QueryRoute:
    tool: str
    arguments: dict = field(default_factory=dict)


def extract_limit(question: str, default: int) -> int:
    match = re.search(
        r"\b(?:top|first|best|limit)\s+(\d+)\b",
        question,
    )

    if not match:
        return default

    limit = int(match.group(1))

    if not 1 <= limit <= 100:
        raise ValueError("Limit must be between 1 and 100.")

    return limit


def route_question(question: str) -> QueryRoute | None:
    q = question.lower().strip()

    if not q:
        return None

    # This version does not support custom filters.
    if re.search(
        r"\b(where|during|between|yesterday|today|tomorrow|"
        r"forecast|predict|prediction|last|this|in|for)\b",
        q,
    ):
        return None

    if re.search(r"\b(20\d{2})\b", q):
        return None

    if any(word in q for word in (
        "customer segment", "customer segments",
        "vip", "premium", "regular customers",
    )):
        return QueryRoute("get_customer_segments")

    if any(word in q for word in (
        "order status", "order statuses",
        "order distribution", "cancelled orders",
        "delivered orders", "pending orders",
    )):
        return QueryRoute("get_order_status")

    if any(word in q for word in (
        "monthly", "month wise", "month-wise",
        "sales trend", "sales trends",
    )):
        return QueryRoute("get_monthly_sales")

    if any(word in q for word in (
        "product", "products",
    )):
        return QueryRoute(
            "get_top_products",
            {"limit": extract_limit(q, 5)},
        )

    if any(word in q for word in (
        "category", "categories",
    )):
        return QueryRoute(
            "get_category_performance",
            {"limit": extract_limit(q, 8)},
        )

    if any(word in q for word in (
        "store", "stores",
    )):
        return QueryRoute(
            "get_store_performance",
            {"limit": extract_limit(q, 20)},
        )

    if any(word in q for word in (
        "kpi", "overall", "total orders",
        "total order value", "average order value",
        "retail summary",
    )):
        return QueryRoute("get_retail_kpis")

    return None
