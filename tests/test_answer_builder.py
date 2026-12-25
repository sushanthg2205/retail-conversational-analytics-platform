from src.conversation.answer_builder import (
    build_answer,
    format_count,
    format_currency,
    format_month,
    format_number,
)


def test_indian_number_formatting():
    assert format_number(3614683121.97) == "3,61,46,83,121.97"


def test_currency_formatting():
    assert format_currency(3614683121.97) == "₹3,61,46,83,121.97"


def test_count_formatting():
    assert format_count(50000) == "50,000"


def test_month_formatting():
    assert format_month("2024-01-01T00:00:00.000") == "January 2024"


def test_kpi_answer_formatting():
    payload = {
        "data": [
            {
                "order_status.total_orders": 50000,
                "order_status.total_order_value": 3614683121.97,
                "order_status.average_order_value": 72293.66,
            }
        ]
    }

    answer = build_answer("get_retail_kpis", payload)

    assert "50,000" in answer
    assert "₹3,61,46,83,121.97" in answer
    assert "₹72,293.66" in answer
    assert "50,000.00" not in answer


def test_top_products_answer():
    payload = {
        "data": [
            {
                "top_products.product_name": "Electronics Item 0290",
                "top_products.product_sales": 51714681.62,
            }
        ]
    }

    answer = build_answer("get_top_products", payload)

    assert "Electronics Item 0290" in answer
    assert "₹5,17,14,681.62" in answer


def test_category_answer():
    payload = {
        "data": [
            {
                "category_performance.category": "Electronics",
                "category_performance.category_sales": 1724678594.29,
            }
        ]
    }

    answer = build_answer("get_category_performance", payload)

    assert "Electronics" in answer
    assert "₹1,72,46,78,594.29" in answer


def test_store_answer():
    payload = {
        "data": [
            {
                "store_performance.store_name": "Retail Store 10",
                "store_performance.city": "Bengaluru",
                "store_performance.total_order_value": 188862513.50,
            }
        ]
    }

    answer = build_answer("get_store_performance", payload)

    assert "Retail Store 10 (Bengaluru)" in answer
    assert "₹18,88,62,513.50" in answer


def test_customer_segment_answer():
    payload = {
        "data": [
            {
                "customer_segment_analytics.customer_segment": "VIP",
                "customer_segment_analytics.total_order_value": 1168428655.80,
            }
        ]
    }

    answer = build_answer("get_customer_segments", payload)

    assert "VIP" in answer
    assert "₹1,16,84,28,655.80" in answer


def test_order_status_answer():
    payload = {
        "data": [
            {
                "order_status.status": "Delivered",
                "order_status.total_orders": 37677,
            }
        ]
    }

    answer = build_answer("get_order_status", payload)

    assert "Delivered: 37,677 orders" in answer
    assert "37,677.00" not in answer


def test_monthly_sales_answer():
    payload = {
        "data": [
            {
                "monthly_sales.month": "2024-01-01T00:00:00.000",
                "monthly_sales.total_order_value": 156738222.24,
            }
        ]
    }

    answer = build_answer("get_monthly_sales", payload)

    assert "January 2024" in answer
    assert "₹15,67,38,222.24" in answer


def test_empty_payload():
    assert (
        build_answer("get_retail_kpis", {"data": []})
        == "No matching analytics records were returned."
    )


def test_unsupported_tool():
    assert (
        build_answer("unknown_tool", {"data": [{"value": 1}]})
        == "Unsupported analytics tool."
    )


def test_note_is_preserved():
    payload = {
        "data": [
            {
                "order_status.status": "Delivered",
                "order_status.total_orders": 37677,
            }
        ],
        "note": "This is a sample analytics note.",
    }

    answer = build_answer("get_order_status", payload)

    assert "This is a sample analytics note." in answer
