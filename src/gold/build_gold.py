import duckdb

from src.config.settings import settings
from src.iceberg.catalog import get_catalog


TABLES = [
    "customers",
    "products",
    "stores",
    "orders",
    "order_items",
]


GOLD_QUERIES = {
    "retail_kpis": """
        SELECT
            COUNT(*) AS total_orders,
            COUNT(DISTINCT customer_id) AS ordering_customers,
            ROUND(SUM(order_total), 2) AS total_order_value,
            ROUND(AVG(order_total), 2) AS average_order_value,
            (
                SELECT COALESCE(SUM(quantity), 0)
                FROM order_items
            ) AS total_units_sold
        FROM orders
    """,

    "monthly_sales": """
        SELECT
            CAST(DATE_TRUNC('month', order_timestamp) AS DATE)
                AS sales_month,
            COUNT(*) AS total_orders,
            COUNT(DISTINCT customer_id) AS ordering_customers,
            ROUND(SUM(order_total), 2) AS total_order_value,
            ROUND(AVG(order_total), 2) AS average_order_value
        FROM orders
        GROUP BY 1
        ORDER BY 1
    """,

    "product_performance": """
        SELECT
            p.product_id,
            p.product_name,
            p.category,
            COUNT(DISTINCT i.order_id) AS total_orders,
            SUM(i.quantity) AS units_sold,
            ROUND(SUM(i.line_amount), 2) AS product_sales
        FROM order_items i
        JOIN orders o
            ON i.order_id = o.order_id
        JOIN products p
            ON i.product_id = p.product_id
        GROUP BY
            p.product_id,
            p.product_name,
            p.category
        ORDER BY product_sales DESC
    """,

    "category_performance": """
        SELECT
            p.category,
            COUNT(DISTINCT i.product_id) AS products_sold,
            COUNT(DISTINCT i.order_id) AS total_orders,
            SUM(i.quantity) AS units_sold,
            ROUND(SUM(i.line_amount), 2) AS category_sales
        FROM order_items i
        JOIN orders o
            ON i.order_id = o.order_id
        JOIN products p
            ON i.product_id = p.product_id
        GROUP BY p.category
        ORDER BY category_sales DESC
    """,

    "store_performance": """
        SELECT
            s.store_id,
            s.store_name,
            s.city,
            s.store_type,
            COUNT(*) AS total_orders,
            COUNT(DISTINCT o.customer_id) AS ordering_customers,
            ROUND(SUM(o.order_total), 2) AS total_order_value,
            ROUND(AVG(o.order_total), 2) AS average_order_value
        FROM orders o
        JOIN stores s
            ON o.store_id = s.store_id
        GROUP BY
            s.store_id,
            s.store_name,
            s.city,
            s.store_type
        ORDER BY total_order_value DESC
    """,

    "customer_segment_analytics": """
        SELECT
            COALESCE(c.customer_segment, 'Unknown/Deleted')
                AS customer_segment,
            COUNT(DISTINCT o.customer_id) AS ordering_customers,
            COUNT(*) AS total_orders,
            ROUND(SUM(o.order_total), 2) AS total_order_value,
            ROUND(AVG(o.order_total), 2) AS average_order_value
        FROM orders o
        LEFT JOIN customers c
            ON o.customer_id = c.customer_id
        GROUP BY 1
        ORDER BY total_order_value DESC
    """,

    "top_products": """
        WITH product_sales AS (
            SELECT
                p.product_id,
                p.product_name,
                p.category,
                SUM(i.quantity) AS units_sold,
                ROUND(SUM(i.line_amount), 2) AS product_sales
            FROM order_items i
            JOIN orders o
                ON i.order_id = o.order_id
            JOIN products p
                ON i.product_id = p.product_id
            GROUP BY
                p.product_id,
                p.product_name,
                p.category
        )
        SELECT
            *,
            ROW_NUMBER() OVER (
                ORDER BY product_sales DESC, product_id
            ) AS sales_rank
        FROM product_sales
        ORDER BY sales_rank
        LIMIT 10
    """,
}


def load_iceberg_tables(connection):
    catalog = get_catalog()

    for name in TABLES:
        table = catalog.load_table(f"retail.{name}")
        arrow_table = table.scan().to_arrow()

        connection.register(name, arrow_table)

        print(f"Loaded {name}: {arrow_table.num_rows:,} rows")


def build_gold():
    settings.GOLD_DIR.mkdir(parents=True, exist_ok=True)

    connection = duckdb.connect(database=":memory:")

    try:
        print("Loading Iceberg tables into DuckDB...\n")
        load_iceberg_tables(connection)

        print("\nBuilding Gold datasets...\n")

        for name, query in GOLD_QUERIES.items():
            result = connection.execute(query).fetch_arrow_table()

            output_dir = settings.GOLD_DIR / name
            output_dir.mkdir(parents=True, exist_ok=True)

            output_file = output_dir / "data.parquet"

            import pyarrow.parquet as pq

            pq.write_table(result, str(output_file))

            print(
                f"CREATED: {name} | "
                f"Rows={result.num_rows:,}"
            )

        print("\nGold analytics pipeline completed.")
        print(f"Gold directory: {settings.GOLD_DIR}")

    finally:
        connection.close()


if __name__ == "__main__":
    build_gold()
