import pytest
from pyspark.sql import functions as F

from src.config.settings import settings
from src.transformations.silver_transformations import (
    create_spark,
    transform_dataset,
)


@pytest.fixture(scope="module")
def spark():
    session = create_spark()
    session.sparkContext.setLogLevel("ERROR")

    yield session

    session.stop()


def test_physical_orders_quarantine(
    spark,
    tmp_path,
    monkeypatch,
):
    # Redirect all test reads and writes to temporary directories.
    bronze_dir = tmp_path / "bronze"
    silver_dir = tmp_path / "silver"
    quarantine_dir = tmp_path / "quarantine"

    monkeypatch.setattr(settings, "BRONZE_DIR", bronze_dir)
    monkeypatch.setattr(settings, "SILVER_DIR", silver_dir)
    monkeypatch.setattr(settings, "QUARANTINE_DIR", quarantine_dir)

    # Create accepted parent datasets.
    customers = spark.createDataFrame(
        [(1,), (2,)],
        "customer_id long",
    )

    stores = spark.createDataFrame(
        [(10,)],
        "store_id long",
    )

    customers.write.mode("overwrite").parquet(
        str(silver_dir / "customers")
    )

    stores.write.mode("overwrite").parquet(
        str(silver_dir / "stores")
    )

    # Create one valid order and three invalid orders.
    orders = spark.createDataFrame(
        [
            (
                101, 1, 10, "2026-01-01 10:00:00",
                "Delivered", 500.0, "UPI",
            ),
            (
                102, 999, 10, "2026-01-02 11:00:00",
                "Delivered", 750.0, "Card",
            ),
            (
                103, 2, 10, "2026-01-03 12:00:00",
                "Unknown", 300.0, "Cash",
            ),
            (
                104, 1, 10, "2026-01-04 13:00:00",
                "Pending", -100.0, "UPI",
            ),
        ],
        schema="""
            order_id long,
            customer_id long,
            store_id long,
            order_timestamp string,
            order_status string,
            order_total double,
            payment_method string
        """,
    )

    orders.write.mode("overwrite").parquet(
        str(bronze_dir / "orders")
    )

    # Execute the actual Silver transformation.
    report = transform_dataset(spark, "orders")

    # Read the physical Parquet outputs.
    accepted = spark.read.parquet(
        str(silver_dir / "orders")
    )

    rejected = spark.read.parquet(
        str(quarantine_dir / "orders")
    )

    # Verify report counts.
    assert report["input_rows"] == 4
    assert report["accepted_rows"] == 1
    assert report["quarantined_rows"] == 3
    assert report["quality_pct"] == 25.0

    # Verify physical output counts.
    assert accepted.count() == 1
    assert rejected.count() == 3

    # Verify the valid order is the only Silver record.
    accepted_ids = {
        row["order_id"]
        for row in accepted.select("order_id").collect()
    }

    assert accepted_ids == {101}
    assert "dq_errors" not in accepted.columns

    # Verify rejected records and their error reasons.
    rejected_errors = {
        row["order_id"]: row["dq_errors"]
        for row in rejected.select(
            "order_id", "dq_errors"
        ).collect()
    }

    assert set(rejected_errors) == {102, 103, 104}

    assert (
        "missing_parent_customers"
        in rejected_errors[102]
    )

    assert (
        "invalid_order_status"
        in rejected_errors[103]
    )

    assert (
        "invalid_order_total"
        in rejected_errors[104]
    )

    # Verify the Bronze input remains unchanged.
    original = spark.read.parquet(
        str(bronze_dir / "orders")
    )

    assert original.count() == 4

    print("\nPhysical quarantine integration test passed.")
    print(f"Quality report: {report}")

    rejected.select(
        "order_id", "dq_errors"
    ).orderBy("order_id").show(truncate=False)
