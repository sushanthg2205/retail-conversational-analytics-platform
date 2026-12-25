import pytest
from pyspark.sql import functions as F

from src.transformations.silver_transformations import (
    create_spark,
    quality_rules,
)


@pytest.fixture(scope="module")
def spark():
    session = create_spark()
    session.sparkContext.setLogLevel("ERROR")

    yield session

    session.stop()


def apply_quality_rules(df, dataset):
    errors = [
        F.when(condition, F.lit(reason))
        for reason, condition in quality_rules(dataset)
    ]

    return df.withColumn(
        "dq_errors",
        F.concat_ws(" | ", *errors),
    )


def test_orders_quarantine(spark):
    records = [
        # Valid order
        (
            1, 101, 1, "2025-01-15 10:30:00",
            "Delivered", "UPI", 1500.0
        ),

        # Invalid customer ID
        (
            2, -1, 1, "2025-01-16 11:00:00",
            "Pending", "Card", 2500.0
        ),

        # Invalid order status
        (
            3, 102, 1, "2025-01-17 12:00:00",
            "Unknown", "UPI", 3000.0
        ),

        # Negative order total
        (
            4, 103, 2, "2025-01-18 13:00:00",
            "Shipped", "Cash", -500.0
        ),

        # Missing payment method
        (
            5, 104, 2, "2025-01-19 14:00:00",
            "Delivered", None, 1200.0
        ),
    ]

    schema = """
        order_id long,
        customer_id long,
        store_id long,
        order_timestamp string,
        order_status string,
        payment_method string,
        order_total double
    """

    df = spark.createDataFrame(records, schema)
    checked = apply_quality_rules(df, "orders").cache()

    try:
        accepted = checked.filter(
            F.col("dq_errors") == ""
        )

        rejected = checked.filter(
            F.col("dq_errors") != ""
        )

        assert accepted.count() == 1
        assert rejected.count() == 4

        errors = {
            row["order_id"]: row["dq_errors"]
            for row in rejected.select(
                "order_id", "dq_errors"
            ).collect()
        }

        assert "invalid_customer_id" in errors[2]
        assert "invalid_order_status" in errors[3]
        assert "invalid_order_total" in errors[4]
        assert "missing_payment_method" in errors[5]

        print("\nOrder quarantine test passed.")

        rejected.select(
            "order_id", "dq_errors"
        ).show(truncate=False)

    finally:
        checked.unpersist()


def test_order_items_quarantine(spark):
    records = [
        # Valid item
        (1, 1, 101, 2, 500.0, 10.0, 900.0),

        # Invalid quantity
        (2, 1, 102, 0, 500.0, 0.0, 0.0),

        # Discount above 100%
        (3, 2, 103, 1, 500.0, 120.0, 0.0),

        # Invalid unit price
        (4, 2, 104, 1, -100.0, 0.0, 100.0),
    ]

    schema = """
        order_item_id long,
        order_id long,
        product_id long,
        quantity long,
        unit_price double,
        discount_pct double,
        line_amount double
    """

    df = spark.createDataFrame(records, schema)
    checked = apply_quality_rules(df, "order_items").cache()

    try:
        accepted = checked.filter(
            F.col("dq_errors") == ""
        )

        rejected = checked.filter(
            F.col("dq_errors") != ""
        )

        assert accepted.count() == 1
        assert rejected.count() == 3

        errors = {
            row["order_item_id"]: row["dq_errors"]
            for row in rejected.select(
                "order_item_id", "dq_errors"
            ).collect()
        }

        assert "invalid_quantity" in errors[2]
        assert "invalid_discount" in errors[3]
        assert "invalid_unit_price" in errors[4]

        print("\nOrder items quarantine test passed.")

        rejected.select(
            "order_item_id", "dq_errors"
        ).show(truncate=False)

    finally:
        checked.unpersist()


def test_multiple_errors_in_single_record(spark):
    records = [
        (1, 1, 101, 0, -100.0, 150.0, -50.0),
    ]

    schema = """
        order_item_id long,
        order_id long,
        product_id long,
        quantity long,
        unit_price double,
        discount_pct double,
        line_amount double
    """

    df = spark.createDataFrame(records, schema)
    checked = apply_quality_rules(df, "order_items")

    errors = checked.first()["dq_errors"]

    assert "invalid_quantity" in errors
    assert "invalid_unit_price" in errors
    assert "invalid_discount" in errors
    assert "invalid_line_amount" in errors
