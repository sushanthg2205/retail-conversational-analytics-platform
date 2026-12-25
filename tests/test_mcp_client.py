
from types import SimpleNamespace

import pytest

from src.conversation.mcp_client import (
    ALLOWED_TOOLS,
    call_analytics_tool,
    parse_tool_result,
)


def make_text_result(payload):
    import json

    return SimpleNamespace(
        isError=False,
        content=[
            SimpleNamespace(
                type="text",
                text=json.dumps(payload),
            )
        ],
    )


def test_allowed_tools_contains_seven_analytics_tools():
    assert len(ALLOWED_TOOLS) == 7


def test_parse_valid_response():
    result = make_text_result({
        "data": [{"total_orders": 50000}],
        "note": "Test response",
    })

    payload = parse_tool_result(result)

    assert payload["data"][0]["total_orders"] == 50000
    assert payload["note"] == "Test response"


def test_parse_empty_data_response():
    result = make_text_result({"data": []})

    payload = parse_tool_result(result)

    assert payload == {"data": []}


def test_parse_mcp_execution_error():
    result = SimpleNamespace(
        isError=True,
        content=["Cube query failed"],
    )

    with pytest.raises(RuntimeError, match="execution failed"):
        parse_tool_result(result)


def test_parse_invalid_json():
    result = SimpleNamespace(
        isError=False,
        content=[
            SimpleNamespace(
                type="text",
                text="not valid json",
            )
        ],
    )

    with pytest.raises(RuntimeError, match="invalid JSON"):
        parse_tool_result(result)


def test_parse_missing_data_field():
    result = make_text_result({"note": "Missing data"})

    with pytest.raises(RuntimeError, match="missing the 'data' field"):
        parse_tool_result(result)


def test_parse_data_must_be_list():
    result = make_text_result({"data": {"orders": 100}})

    with pytest.raises(RuntimeError, match="must be a list"):
        parse_tool_result(result)


def test_parse_non_json_content():
    result = SimpleNamespace(
        isError=False,
        content=[
            SimpleNamespace(
                type="image",
                data="example",
            )
        ],
    )

    with pytest.raises(RuntimeError, match="no valid JSON object"):
        parse_tool_result(result)


def test_parse_structured_content():
    result = SimpleNamespace(
        isError=False,
        structuredContent={"data": [{"value": 10}]},
        content=[],
    )

    payload = parse_tool_result(result)

    assert payload["data"] == [{"value": 10}]


def test_reject_unsupported_tool():
    with pytest.raises(ValueError, match="Unsupported tool"):
        import asyncio

        asyncio.run(call_analytics_tool("delete_all_data"))


def test_reject_invalid_arguments():
    with pytest.raises(ValueError, match="dictionary"):
        import asyncio

        asyncio.run(
            call_analytics_tool(
                "get_top_products",
                arguments="invalid",
            )
        )
