
import pytest

from src.mcp_server import analytics_tools


SAMPLE_ROWS = [{"total_orders": "50000"}]


class FakeCube:
    def __init__(self, rows=None, error=None):
        self.rows = rows if rows is not None else SAMPLE_ROWS
        self.error = error
        self.last_query = None

    def load(self, query):
        self.last_query = query

        if self.error:
            raise self.error

        return self.rows


@pytest.fixture
def fake_cube(monkeypatch):
    client = FakeCube()
    monkeypatch.setattr(analytics_tools, "cube", client)
    return client


@pytest.mark.parametrize(
    ("tool", "expected_limit"),
    [
        (analytics_tools.get_top_products, 5),
        (analytics_tools.get_category_performance, 8),
        (analytics_tools.get_store_performance, 20),
    ],
)
def test_default_analytics_limits(fake_cube, tool, expected_limit):
    result = tool()

    assert fake_cube.last_query["limit"] == expected_limit
    assert result["data"] == SAMPLE_ROWS


@pytest.mark.parametrize(
    ("tool", "expected_limit"),
    [
        (analytics_tools.get_top_products, 10),
        (analytics_tools.get_category_performance, 15),
        (analytics_tools.get_store_performance, 25),
    ],
)
def test_custom_analytics_limits(fake_cube, tool, expected_limit):
    result = tool(limit=expected_limit)

    assert fake_cube.last_query["limit"] == expected_limit
    assert result["data"] == SAMPLE_ROWS


@pytest.mark.parametrize(
    "limit",
    [0, -1, 101, 1.5, True, False, "5", None],
)
def test_invalid_analytics_limits_are_rejected(limit):
    with pytest.raises(ValueError, match="integer between 1 and 100"):
        analytics_tools.validate_limit(limit)


@pytest.mark.parametrize(
    "limit",
    [1, 5, 50, 100],
)
def test_valid_analytics_limits_are_accepted(limit):
    assert analytics_tools.validate_limit(limit) == limit


@pytest.mark.parametrize(
    ("tool", "expected_note"),
    [
        (
            analytics_tools.get_retail_kpis,
            "Includes all order statuses, including cancelled orders.",
        ),
        (
            analytics_tools.get_top_products,
            "Ranked by product line sales value.",
        ),
        (
            analytics_tools.get_category_performance,
            "Orders may contain multiple categories.",
        ),
        (
            analytics_tools.get_customer_segments,
            "Unknown/Deleted preserves historical orders.",
        ),
    ],
)
def test_analytics_notes_are_preserved(fake_cube, tool, expected_note):
    result = tool()

    assert result["note"] == expected_note


@pytest.mark.parametrize(
    "tool",
    [
        analytics_tools.get_retail_kpis,
        analytics_tools.get_monthly_sales,
        analytics_tools.get_top_products,
        analytics_tools.get_category_performance,
        analytics_tools.get_store_performance,
        analytics_tools.get_customer_segments,
        analytics_tools.get_order_status,
    ],
)
def test_all_seven_analytics_tools_return_data(fake_cube, tool):
    result = tool()

    assert result["data"] == SAMPLE_ROWS
    assert isinstance(fake_cube.last_query, dict)


def test_cube_error_propagates(fake_cube, monkeypatch):
    fake_cube.error = RuntimeError("Cube unavailable")

    with pytest.raises(RuntimeError, match="Cube unavailable"):
        analytics_tools.get_retail_kpis()


def test_empty_cube_result_is_preserved(fake_cube):
    fake_cube.rows = []

    result = analytics_tools.get_retail_kpis()

    assert result["data"] == []
