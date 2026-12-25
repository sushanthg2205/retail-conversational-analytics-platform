
from src.mcp_server.cube_client import CubeClient


cube = CubeClient()


def validate_limit(limit: int) -> int:
    """Validate analytics result limits."""

    if (
        isinstance(limit, bool)
        or not isinstance(limit, int)
        or not 1 <= limit <= 100
    ):
        raise ValueError(
            "limit must be an integer between 1 and 100"
        )

    return limit


def get_retail_kpis() -> dict:
    rows = cube.load({
        "measures": [
            "order_status.total_orders",
            "order_status.total_order_value",
            "order_status.average_order_value",
        ]
    })

    return {
        "data": rows,
        "note": "Includes all order statuses, including cancelled orders.",
    }


def get_monthly_sales() -> dict:
    rows = cube.load({
        "measures": [
            "monthly_sales.total_orders",
            "monthly_sales.total_order_value",
            "monthly_sales.average_order_value",
        ],
        "dimensions": [
            "monthly_sales.month",
        ],
        "order": {
            "monthly_sales.month": "asc",
        },
    })

    return {"data": rows}


def get_top_products(limit: int = 5) -> dict:
    rows = cube.load({
        "measures": [
            "top_products.product_sales",
            "top_products.units_sold",
        ],
        "dimensions": [
            "top_products.product_id",
            "top_products.product_name",
            "top_products.category",
            "top_products.sales_rank",
        ],
        "order": {
            "top_products.product_sales": "desc",
        },
        "limit": validate_limit(limit),
    })

    return {
        "data": rows,
        "note": "Ranked by product line sales value.",
    }


def get_category_performance(limit: int = 8) -> dict:
    rows = cube.load({
        "measures": [
            "category_performance.products_sold",
            "category_performance.total_orders",
            "category_performance.units_sold",
            "category_performance.category_sales",
        ],
        "dimensions": [
            "category_performance.category",
        ],
        "order": {
            "category_performance.category_sales": "desc",
        },
        "limit": validate_limit(limit),
    })

    return {
        "data": rows,
        "note": "Orders may contain multiple categories.",
    }


def get_store_performance(limit: int = 20) -> dict:
    rows = cube.load({
        "measures": [
            "store_performance.total_orders",
            "store_performance.ordering_customers",
            "store_performance.total_order_value",
            "store_performance.average_order_value",
        ],
        "dimensions": [
            "store_performance.store_id",
            "store_performance.store_name",
            "store_performance.city",
            "store_performance.store_type",
        ],
        "order": {
            "store_performance.total_order_value": "desc",
        },
        "limit": validate_limit(limit),
    })

    return {"data": rows}


def get_customer_segments() -> dict:
    rows = cube.load({
        "measures": [
            "customer_segment_analytics.ordering_customers",
            "customer_segment_analytics.total_orders",
            "customer_segment_analytics.total_order_value",
            "customer_segment_analytics.average_order_value",
        ],
        "dimensions": [
            "customer_segment_analytics.customer_segment",
        ],
        "order": {
            "customer_segment_analytics.total_order_value": "desc",
        },
    })

    return {
        "data": rows,
        "note": "Unknown/Deleted preserves historical orders.",
    }


def get_order_status() -> dict:
    rows = cube.load({
        "measures": [
            "order_status.total_orders",
            "order_status.total_order_value",
            "order_status.average_order_value",
        ],
        "dimensions": [
            "order_status.status",
        ],
        "order": {
            "order_status.total_orders": "desc",
        },
    })

    return {"data": rows}
