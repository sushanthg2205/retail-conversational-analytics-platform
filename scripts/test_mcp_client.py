import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


EXPECTED_TOOLS = {
    "get_retail_kpis",
    "get_monthly_sales",
    "get_top_products",
    "get_category_performance",
    "get_store_performance",
    "get_customer_segments",
    "get_order_status",
}


async def main():
    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "src.mcp_server.server"],
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            print("\nMCP connection initialized successfully.")

            response = await session.list_tools()
            actual_tools = {tool.name for tool in response.tools}

            print("\nDiscovered tools:")

            for name in sorted(actual_tools):
                print(f" - {name}")

            print(f"\nTotal tools: {len(actual_tools)}")

            if actual_tools != EXPECTED_TOOLS:
                raise RuntimeError(
                    f"Unexpected tool list: {actual_tools}"
                )

            print("\nExecuting MCP tool calls...")

            for name in sorted(EXPECTED_TOOLS):
                result = await session.call_tool(
                    name,
                    arguments={},
                )

                if result.isError:
                    raise RuntimeError(
                        f"{name} failed: {result.content}"
                    )

                if not result.content:
                    raise RuntimeError(
                        f"{name} returned empty content"
                    )

                print(f"PASS: {name}")

            print("\nAll 7 MCP tools passed successfully.")


if __name__ == "__main__":
    asyncio.run(main())
