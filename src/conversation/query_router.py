
import re
from dataclasses import dataclass, field


@dataclass
class QueryRoute:
    tool: str
    arguments: dict = field(default_factory=dict)


def extract_limit(question: str, default: int) -> int:
    """Extract and validate a numeric result limit from a question."""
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


def contains_phrase(question: str, phrases: tuple[str, ...]) -> bool:
    """Match complete words without matching hyphenated compounds."""
    return any(
        re.search(
            rf"(?<![\w-]){re.escape(phrase)}(?![\w-])",
            question,
        )
        for phrase in phrases
    )


def has_unsupported_filter(question: str) -> bool:
    """Detect date-based questions and unsupported filtering requests."""
    unsupported_patterns = (
        r"\bwhere\b",
        r"\bduring\b",
        r"\bbetween\b",
        r"\byesterday\b",
        r"\btoday\b",
        r"\btomorrow\b",
        r"\bforecast\b",
        r"\bpredict(?:ion)?\b",
        r"\b(?:last|this|next)\s+"
        r"(?:month|week|year|quarter|day|"
        r"\d+\s+days?)\b",
        r"\b(?:in|for)\s+"
        r"(?:20\d{2}|"
        r"january|february|march|april|may|june|"
        r"july|august|september|october|november|december)\b",
        r"\bfor\s+the\s+(?:last|past|next)\b",
    )

    return any(
        re.search(pattern, question)
        for pattern in unsupported_patterns
    )


def route_question(question: str) -> QueryRoute | None:
    """Map supported retail analytics questions to MCP tools."""
    if not isinstance(question, str):
        return None

    q = question.lower().strip()

    if not q:
        return None

    if has_unsupported_filter(q):
        return None

    # Customer segment analytics
    if contains_phrase(
        q,
        (
            "customer segment",
            "customer segments",
            "vip",
            "premium",
            "regular customers",
        ),
    ):
        return QueryRoute("get_customer_segments")

    # Order status analytics
    if contains_phrase(
        q,
        (
            "order status",
            "order statuses",
            "order distribution",
            "cancelled orders",
            "delivered orders",
            "pending orders",
        ),
    ):
        return QueryRoute("get_order_status")

    # Monthly sales analytics
    if contains_phrase(
        q,
        (
            "monthly",
            "month wise",
            "month-wise",
            "sales trend",
            "sales trends",
        ),
    ):
        return QueryRoute("get_monthly_sales")

    # Product analytics
    if contains_phrase(q, ("product", "products")):
        return QueryRoute(
            "get_top_products",
            {"limit": extract_limit(q, 5)},
        )

    # Category analytics
    if contains_phrase(q, ("category", "categories")):
        return QueryRoute(
            "get_category_performance",
            {"limit": extract_limit(q, 8)},
        )

    # Store analytics
    if contains_phrase(q, ("store", "stores")):
        return QueryRoute(
            "get_store_performance",
            {"limit": extract_limit(q, 20)},
        )

    # Overall retail KPIs
    if contains_phrase(
        q,
        (
            "kpi",
            "overall",
            "total orders",
            "total order value",
            "average order value",
            "retail summary",
        ),
    ):
        return QueryRoute("get_retail_kpis")

    return None
