
import json
import sys
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


ALLOWED_TOOLS = {
    "get_retail_kpis",
    "get_monthly_sales",
    "get_top_products",
    "get_category_performance",
    "get_store_performance",
    "get_customer_segments",
    "get_order_status",
}


def parse_tool_result(result: Any) -> dict:
    """Validate and extract the response returned by an MCP tool."""

    if getattr(result, "isError", False):
        raise RuntimeError(
            f"MCP tool execution failed: {result.content}"
        )

    structured_content = getattr(
        result,
        "structuredContent",
        None,
    )

    if isinstance(structured_content, dict):
        payload = structured_content
    else:
        payload = None

        for content in getattr(result, "content", []):
            if getattr(content, "type", None) != "text":
                continue

            try:
                parsed = json.loads(content.text)
            except (json.JSONDecodeError, TypeError) as exc:
                raise RuntimeError(
                    "MCP tool returned invalid JSON."
                ) from exc

            if isinstance(parsed, dict):
                payload = parsed
                break

        if payload is None:
            raise RuntimeError(
                "MCP tool returned no valid JSON object."
            )

    if "data" not in payload:
        raise RuntimeError(
            "MCP tool response is missing the 'data' field."
        )

    if not isinstance(payload["data"], list):
        raise RuntimeError(
            "MCP tool response field 'data' must be a list."
        )

    return payload


async def call_analytics_tool(
    tool_name: str,
    arguments: dict | None = None,
) -> dict:
    """Call an approved analytics tool through the MCP server."""

    if tool_name not in ALLOWED_TOOLS:
        raise ValueError(f"Unsupported tool: {tool_name}")

    if arguments is not None and not isinstance(arguments, dict):
        raise ValueError("Tool arguments must be a dictionary.")

    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "src.mcp_server.server"],
    )

    try:
        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()

                result = await session.call_tool(
                    tool_name,
                    arguments=arguments or {},
                )

                return parse_tool_result(result)

    except (ValueError, RuntimeError):
        raise

    except Exception as exc:
        raise RuntimeError(
            f"Unable to communicate with the MCP analytics server: {exc}"
        ) from exc
