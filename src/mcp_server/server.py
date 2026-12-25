from mcp.server.fastmcp import FastMCP

from src.mcp_server import analytics_tools


mcp = FastMCP("Retail Conversational Analytics")


@mcp.tool()
def get_retail_kpis() -> dict:
    """Get total orders, total order value and average order value."""
    return analytics_tools.get_retail_kpis()


@mcp.tool()
def get_monthly_sales() -> dict:
    """Get monthly order counts, order value and average order value."""
    return analytics_tools.get_monthly_sales()


@mcp.tool()
def get_top_products(limit: int = 5) -> dict:
    """Get top products ranked by product line sales value."""
    return analytics_tools.get_top_products(limit)


@mcp.tool()
def get_category_performance(limit: int = 8) -> dict:
    """Get category performance ranked by category sales value."""
    return analytics_tools.get_category_performance(limit)


@mcp.tool()
def get_store_performance(limit: int = 20) -> dict:
    """Get store performance ranked by total order value."""
    return analytics_tools.get_store_performance(limit)


@mcp.tool()
def get_customer_segments() -> dict:
    """Compare customer segments by orders and total order value."""
    return analytics_tools.get_customer_segments()


@mcp.tool()
def get_order_status() -> dict:
    """Get order counts and order values grouped by status."""
    return analytics_tools.get_order_status()


if __name__ == "__main__":
    mcp.run(transport="stdio")
