import pytest
from pyspark.sql import functions as F

from src.transformations.silver_transformations import create_spark
from src.transformations.integrity_validation import (
    validate_primary_key,
    validate_foreign_key,
)


@pytest.fixture(scope="module")
def spark():
    session = create_spark()
    session.sparkContext.setLogLevel("ERROR")

    yield session

    session.stop()


def test_duplicate_primary_keys(spark):
    records = [
        (1, "Customer A", ""),
        (2, "Customer B", ""),
        (2, "Customer C", ""),
        (3, "Customer D", ""),
    ]

    df = spark.createDataFrame(
        records,
        ["customer_id", "customer_name", "dq_errors"],
    )

    checked = validate_primary_key(df, "customer_id")

    valid = checked.filter(F.col("dq_errors") == "")
    rejected = checked.filter(F.col("dq_errors") != "")

    assert valid.count() == 2
    assert rejected.count() == 2

    rejected_rows = rejected.collect()

    assert all(
        row["customer_id"] == 2
        for row in rejected_rows
    )

    assert all(
        "duplicate_primary_key" in row["dq_errors"]
        for row in rejected_rows
    )

    print("\nDuplicate primary key test passed.")


def test_missing_customer_reference(spark):
    customers = spark.createDataFrame(
        [(101,), (102,)],
        ["customer_id"],
    )

    orders = spark.createDataFrame(
        [
            (1, 101, ""),
            (2, 102, ""),
            (3, 999, ""),
        ],
        ["order_id", "customer_id", "dq_errors"],
    )

    checked = validate_foreign_key(
        df=orders,
        parent_df=customers,
        foreign_key="customer_id",
        parent_key="customer_id",
        error_reason="missing_parent_customers",
    )

    valid = checked.filter(F.col("dq_errors") == "")
    rejected = checked.filter(F.col("dq_errors") != "")

    assert valid.count() == 2
    assert rejected.count() == 1

    row = rejected.first()

    assert row["order_id"] == 3
    assert row["dq_errors"] == "missing_parent_customers"

    print("\nMissing customer reference test passed.")


def test_missing_product_reference(spark):
    products = spark.createDataFrame(
        [(10,), (20,)],
        ["product_id"],
    )

    items = spark.createDataFrame(
        [
            (1, 10, ""),
            (2, 999, ""),
        ],
        ["order_item_id", "product_id", "dq_errors"],
    )

    checked = validate_foreign_key(
        df=items,
        parent_df=products,
        foreign_key="product_id",
        parent_key="product_id",
        error_reason="missing_parent_products",
    )

    valid = checked.filter(F.col("dq_errors") == "")
    rejected = checked.filter(F.col("dq_errors") != "")

    assert valid.count() == 1
    assert rejected.count() == 1

    row = rejected.first()

    assert row["order_item_id"] == 2
    assert row["dq_errors"] == "missing_parent_products"

    print("\nMissing product reference test passed.")


def test_existing_errors_are_preserved(spark):
    parents = spark.createDataFrame(
        [(1,)],
        ["order_id"],
    )

    items = spark.createDataFrame(
        [(1, 999, "invalid_quantity")],
        ["order_item_id", "order_id", "dq_errors"],
    )

    checked = validate_foreign_key(
        df=items,
        parent_df=parents,
        foreign_key="order_id",
        parent_key="order_id",
        error_reason="missing_parent_orders",
    )

    errors = checked.first()["dq_errors"]

    assert "invalid_quantity" in errors
    assert "missing_parent_orders" in errors

    print("\nMultiple integrity errors test passed.")
