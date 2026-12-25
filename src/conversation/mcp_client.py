import json
import sys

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


async def call_analytics_tool(
    tool_name: str,
    arguments: dict | None = None,
) -> dict:
    if tool_name not in ALLOWED_TOOLS:
        raise ValueError(f"Unsupported tool: {tool_name}")

    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "src.mcp_server.server"],
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            result = await session.call_tool(
                tool_name,
                arguments=arguments or {},
            )

            if result.isError:
                raise RuntimeError(
                    f"MCP tool failed: {result.content}"
                )

            for content in result.content:
                if content.type == "text":
                    try:
                        payload = json.loads(content.text)
                    except json.JSONDecodeError:
                        continue

                    if isinstance(payload, dict) and "data" in payload:
                        return payload

            raise RuntimeError(
                "MCP tool returned an unexpected response."
            )
