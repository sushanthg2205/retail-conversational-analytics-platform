import duckdb
import pyarrow.parquet as pq

from src.config.settings import settings
from src.iceberg.catalog import get_catalog


def reconcile_orders():
    catalog = get_catalog()
    con = duckdb.connect(database=":memory:")

    try:
        for name in ["orders", "order_items"]:
            table = catalog.load_table(f"retail.{name}")
            con.register(name, table.scan().to_arrow())

        print("Checking order reconciliation...\n")

        con.execute("""
            CREATE TEMP TABLE item_totals AS
            SELECT
                order_id,
                COUNT(*) AS item_rows,
                SUM(quantity) AS units,
                SUM(
                    CAST(line_amount AS DECIMAL(18, 2))
                ) AS items_total
            FROM order_items
            GROUP BY order_id
        """)

        con.execute("""
            CREATE TEMP TABLE order_reconciliation AS
            SELECT
                o.order_id,
                o.order_status,
                CAST(o.order_total AS DECIMAL(18, 2))
                    AS order_total,
                COALESCE(i.items_total, 0) AS items_total,
                COALESCE(i.item_rows, 0) AS item_rows,
                ABS(
                    CAST(o.order_total AS DECIMAL(18, 2))
                    - COALESCE(i.items_total, 0)
                ) AS difference
            FROM orders o
            LEFT JOIN item_totals i
                ON o.order_id = i.order_id
        """)

        total_orders = con.execute("""
            SELECT COUNT(*)
            FROM order_reconciliation
        """).fetchone()[0]

        missing_items = con.execute("""
            SELECT COUNT(*)
            FROM order_reconciliation
            WHERE item_rows = 0
        """).fetchone()[0]

        mismatched_orders = con.execute("""
            SELECT COUNT(*)
            FROM order_reconciliation
            WHERE difference > 0.01
               OR order_total IS NULL
        """).fetchone()[0]

        orphan_items = con.execute("""
            SELECT COUNT(*)
            FROM order_items i
            LEFT JOIN orders o
                ON i.order_id = o.order_id
            WHERE o.order_id IS NULL
        """).fetchone()[0]

        order_value = con.execute("""
            SELECT COALESCE(
                SUM(CAST(order_total AS DECIMAL(18, 2))),
                0
            )
            FROM orders
        """).fetchone()[0]

        item_value = con.execute("""
            SELECT COALESCE(
                SUM(CAST(line_amount AS DECIMAL(18, 2))),
                0
            )
            FROM order_items
        """).fetchone()[0]

        difference = abs(order_value - item_value)

        print(f"Total orders: {total_orders:,}")
        print(f"Orders without items: {missing_items:,}")
        print(f"Mismatched orders: {mismatched_orders:,}")
        print(f"Orphan items: {orphan_items:,}")
        print(f"Total order value: {order_value:,.2f}")
        print(f"Total item value: {item_value:,.2f}")
        print(f"Value difference: {difference:,.2f}")

        passed = (
            total_orders > 0
            and missing_items == 0
            and mismatched_orders == 0
            and orphan_items == 0
            and difference <= 0.01
        )

        if not passed:
            print("\nReconciliation: FAIL")

            samples = con.execute("""
                SELECT *
                FROM order_reconciliation
                WHERE item_rows = 0
                   OR difference > 0.01
                   OR order_total IS NULL
                LIMIT 10
            """).fetchall()

            print("Sample order discrepancies:", samples)
            raise SystemExit(1)

        print("\nReconciliation: PASS")

        print("\nBuilding order status analytics...\n")

        result = con.execute("""
            SELECT
                order_status,
                COUNT(*) AS total_orders,
                COUNT(DISTINCT customer_id)
                    AS ordering_customers,
                ROUND(SUM(order_total), 2)
                    AS total_order_value,
                ROUND(AVG(order_total), 2)
                    AS average_order_value
            FROM orders
            GROUP BY order_status
            ORDER BY total_order_value DESC
        """).fetch_arrow_table()

        output_dir = settings.GOLD_DIR / "order_status_analytics"
        output_dir.mkdir(parents=True, exist_ok=True)

        output_file = output_dir / "data.parquet"
        pq.write_table(result, str(output_file))

        for row in result.to_pylist():
            print(
                f"{row['order_status']} | "
                f"Orders={row['total_orders']:,} | "
                f"Value={row['total_order_value']:,.2f}"
            )

        print(f"\nCREATED: {output_file}")
        print("Status analytics completed successfully.")

    finally:
        con.close()


if __name__ == "__main__":
    reconcile_orders()
