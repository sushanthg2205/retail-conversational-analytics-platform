
import pytest

from src.conversation.query_router import (
    QueryRoute,
    extract_limit,
    route_question,
)


@pytest.mark.parametrize(
    ("question", "expected_tool", "expected_arguments"),
    [
        (
            "What are the overall retail KPIs?",
            "get_retail_kpis",
            {},
        ),
        (
            "Show top 5 products",
            "get_top_products",
            {"limit": 5},
        ),
        (
            "Show top 3 categories",
            "get_category_performance",
            {"limit": 3},
        ),
        (
            "Show top 5 stores",
            "get_store_performance",
            {"limit": 5},
        ),
        (
            "Compare customer segments",
            "get_customer_segments",
            {},
        ),
        (
            "Show order status distribution",
            "get_order_status",
            {},
        ),
        (
            "Show monthly sales trends",
            "get_monthly_sales",
            {},
        ),
    ],
)
def test_supported_questions(
    question,
    expected_tool,
    expected_arguments,
):
    route = route_question(question)

    assert route == QueryRoute(
        expected_tool,
        expected_arguments,
    )


@pytest.mark.parametrize(
    ("question", "expected_limit"),
    [
        ("Show products", 5),
        ("Show top 10 products", 10),
        ("Show first 7 products", 7),
        ("Show best 12 products", 12),
        ("Show limit 20 products", 20),
        ("Show top 15 categories", 15),
        ("Show first 6 stores", 6),
    ],
)
def test_default_and_custom_limits(question, expected_limit):
    route = route_question(question)

    assert route is not None
    assert route.arguments["limit"] == expected_limit


@pytest.mark.parametrize(
    "question",
    [
        "Show top 0 products",
        "Show top 101 products",
        "Show first 0 stores",
        "Show best 200 categories",
    ],
)
def test_invalid_limits_raise_value_error(question):
    with pytest.raises(
        ValueError,
        match="Limit must be between 1 and 100",
    ):
        route_question(question)


@pytest.mark.parametrize(
    "question",
    [
        "",
        "   ",
        "What is the weather?",
        "Tell me a joke",
        "Show me something interesting",
        "production metrics",
        "storefront performance",
        "productivity analytics",
        "category-related discussion",
    ],
)
def test_unsupported_questions_return_none(question):
    assert route_question(question) is None


@pytest.mark.parametrize(
    "question",
    [
        "Show products where category is Electronics",
        "Show sales during January",
        "Compare sales between January and March",
        "Show yesterday's sales",
        "Show today's sales",
        "Show tomorrow's orders",
        "Forecast next quarter sales",
        "Predict product demand",
        "Show sales for the last month",
        "Show orders this week",
        "Show sales in 2025",
        "Show sales for January",
    ],
)
def test_unsupported_filters_return_none(question):
    assert route_question(question) is None


@pytest.mark.parametrize(
    ("question", "expected_tool"),
    [
        ("Show products in the dashboard", "get_top_products"),
        ("Show sales for products", "get_top_products"),
        ("Show store performance", "get_store_performance"),
        ("Show category performance", "get_category_performance"),
        ("Show monthly sales", "get_monthly_sales"),
        ("Show VIP customers", "get_customer_segments"),
    ],
)
def test_ordinary_words_do_not_trigger_filter_rejection(
    question,
    expected_tool,
):
    route = route_question(question)

    assert route is not None
    assert route.tool == expected_tool


@pytest.mark.parametrize(
    "question",
    [
        None,
        123,
        10.5,
        [],
    ],
)
def test_non_string_questions_return_none(question):
    assert route_question(question) is None


def test_extract_limit_uses_default_when_no_limit_is_present():
    assert extract_limit("Show products", 5) == 5


def test_extract_limit_uses_first_matching_limit():
    assert extract_limit("Show top 10 products, first 5", 5) == 10


def test_extract_limit_accepts_boundary_values():
    assert extract_limit("Show top 1 products", 5) == 1
    assert extract_limit("Show top 100 products", 5) == 100
