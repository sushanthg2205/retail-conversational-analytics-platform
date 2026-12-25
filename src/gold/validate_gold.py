import duckdb

from src.config.settings import settings
from src.iceberg.catalog import get_catalog


def validate_gold():
    con = duckdb.connect()
    catalog = get_catalog()

    try:
        for name in ["orders", "order_items", "customers"]:
            table = catalog.load_table(f"retail.{name}")
            con.register(name, table.scan().to_arrow())

        def gold(name):
            return str(settings.GOLD_DIR / name / "data.parquet")

        def scalar(sql, params=None):
            return con.execute(sql, params or []).fetchone()[0]

        def check(name, actual, expected, tolerance=0):
            passed = (
                actual is not None
                and expected is not None
                and abs(actual - expected) <= tolerance
            )

            print(
                f"{'PASS' if passed else 'FAIL'}: {name} | "
                f"actual={actual} | expected={expected}"
            )

            return passed

        source_orders = scalar("SELECT COUNT(*) FROM orders")

        source_value = scalar("""
            SELECT ROUND(SUM(order_total), 2)
            FROM orders
        """)

        source_units = scalar("""
            SELECT SUM(quantity)
            FROM order_items
        """)

        results = []

        results.append(check(
            "KPI order count",
            scalar(
                "SELECT total_orders FROM read_parquet(?)",
                [gold("retail_kpis")]
            ),
            source_orders
        ))

        results.append(check(
            "KPI order value",
            scalar(
                "SELECT total_order_value FROM read_parquet(?)",
                [gold("retail_kpis")]
            ),
            source_value,
            0.01
        ))

        results.append(check(
            "KPI units",
            scalar(
                "SELECT total_units_sold FROM read_parquet(?)",
                [gold("retail_kpis")]
            ),
            source_units
        ))

        for dataset in [
            "monthly_sales",
            "store_performance",
            "customer_segment_analytics"
        ]:
            results.append(check(
                f"{dataset} order count",
                scalar(
                    "SELECT SUM(total_orders) FROM read_parquet(?)",
                    [gold(dataset)]
                ),
                source_orders
            ))

            results.append(check(
                f"{dataset} order value",
                scalar(
                    """
                    SELECT ROUND(SUM(total_order_value), 2)
                    FROM read_parquet(?)
                    """,
                    [gold(dataset)]
                ),
                source_value,
                0.05
            ))

        results.append(check(
            "Product performance rows",
            scalar(
                "SELECT COUNT(*) FROM read_parquet(?)",
                [gold("product_performance")]
            ),
            500
        ))

        results.append(check(
            "Top products rows",
            scalar(
                "SELECT COUNT(*) FROM read_parquet(?)",
                [gold("top_products")]
            ),
            10
        ))

        print(
            "\nGold validation:",
            "PASS" if all(results) else "FAIL"
        )

        if not all(results):
            raise SystemExit(1)

    finally:
        con.close()


if __name__ == "__main__":
    validate_gold()
