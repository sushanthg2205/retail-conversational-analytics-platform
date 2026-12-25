from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from src.config.settings import settings
from src.transformations.integrity_validation import (
    validate_primary_key,
    validate_foreign_key,
)


PRIMARY_KEYS = {
    "customers": "customer_id",
    "products": "product_id",
    "stores": "store_id",
    "orders": "order_id",
    "order_items": "order_item_id",
}


RELATIONSHIPS = {
    "orders": [
        ("customer_id", "customers"),
        ("store_id", "stores"),
    ],
    "order_items": [
        ("order_id", "orders"),
        ("product_id", "products"),
    ],
}


PROCESSING_ORDER = [
    "customers",
    "products",
    "stores",
    "orders",
    "order_items",
]


def create_spark():
    return (
        SparkSession.builder
        .appName("RetailSilverTransformation")
        .master("local[2]")
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.sql.session.timeZone", "UTC")
        .getOrCreate()
    )


def required_text(column):
    return (
        F.col(column).isNotNull()
        & (F.length(F.trim(F.col(column))) > 0)
    )


def quality_rules(name):
    pk = PRIMARY_KEYS[name]

    rules = [
        (
            "invalid_primary_key",
            F.col(pk).isNull() | (F.col(pk) <= 0),
        )
    ]

    if name == "customers":
        rules.extend([
            (
                "missing_name",
                ~required_text("customer_name"),
            ),
            (
                "missing_city",
                ~required_text("city"),
            ),
            (
                "invalid_signup_date",
                F.to_date("signup_date").isNull(),
            ),
            (
                "invalid_segment",
                F.col("customer_segment").isNull()
                | ~F.col("customer_segment").isin(
                    "Regular",
                    "Premium",
                    "VIP",
                ),
            ),
        ])

    elif name == "products":
        rules.extend([
            (
                "missing_product_name",
                ~required_text("product_name"),
            ),
            (
                "missing_category",
                ~required_text("category"),
            ),
            (
                "invalid_price",
                F.col("unit_price").isNull()
                | (F.col("unit_price") <= 0),
            ),
        ])

    elif name == "stores":
        rules.extend([
            (
                "missing_store_name",
                ~required_text("store_name"),
            ),
            (
                "missing_city",
                ~required_text("city"),
            ),
            (
                "missing_store_type",
                ~required_text("store_type"),
            ),
        ])

    elif name == "orders":
        rules.extend([
            (
                "invalid_customer_id",
                F.col("customer_id").isNull()
                | (F.col("customer_id") <= 0),
            ),
            (
                "invalid_store_id",
                F.col("store_id").isNull()
                | (F.col("store_id") <= 0),
            ),
            (
                "invalid_order_timestamp",
                F.to_timestamp("order_timestamp").isNull(),
            ),
            (
                "invalid_order_status",
                F.col("order_status").isNull()
                | ~F.col("order_status").isin(
                    "Delivered",
                    "Shipped",
                    "Pending",
                    "Cancelled",
                ),
            ),
            (
                "invalid_order_total",
                F.col("order_total").isNull()
                | (F.col("order_total") < 0),
            ),
            (
                "missing_payment_method",
                ~required_text("payment_method"),
            ),
        ])

    elif name == "order_items":
        rules.extend([
            (
                "invalid_order_id",
                F.col("order_id").isNull()
                | (F.col("order_id") <= 0),
            ),
            (
                "invalid_product_id",
                F.col("product_id").isNull()
                | (F.col("product_id") <= 0),
            ),
            (
                "invalid_quantity",
                F.col("quantity").isNull()
                | (F.col("quantity") <= 0),
            ),
            (
                "invalid_unit_price",
                F.col("unit_price").isNull()
                | (F.col("unit_price") <= 0),
            ),
            (
                "invalid_discount",
                F.col("discount_pct").isNull()
                | (F.col("discount_pct") < 0)
                | (F.col("discount_pct") > 100),
            ),
            (
                "invalid_line_amount",
                F.col("line_amount").isNull()
                | (F.col("line_amount") < 0),
            ),
        ])

    return rules


def transform_dataset(spark, name):
    source = settings.BRONZE_DIR / name

    df = spark.read.parquet(str(source))

    # Trim whitespace from business text columns.
    for column, dtype in df.dtypes:
        if dtype == "string":
            df = df.withColumn(
                column,
                F.trim(F.col(column)),
            )

    # Apply row-level validation rules.
    errors = [
        F.when(condition, F.lit(reason))
        for reason, condition in quality_rules(name)
    ]

    df = df.withColumn(
        "dq_errors",
        F.concat_ws(" | ", *errors),
    )

    # Reject all records sharing a duplicate primary key.
    df = validate_primary_key(
        df,
        PRIMARY_KEYS[name],
    )

    # Validate foreign keys against accepted Silver records.
    for foreign_key, parent in RELATIONSHIPS.get(name, []):
        parent_df = spark.read.parquet(
            str(settings.SILVER_DIR / parent)
        )

        df = validate_foreign_key(
            df=df,
            parent_df=parent_df,
            foreign_key=foreign_key,
            parent_key=PRIMARY_KEYS[parent],
            error_reason=f"missing_parent_{parent}",
        )

    # Separate valid and rejected records.
    valid = (
        df.filter(F.col("dq_errors") == "")
        .drop("dq_errors")
    )

    rejected = df.filter(
        F.col("dq_errors") != ""
    )

    # Convert date strings to proper Spark data types.
    if name == "customers":
        valid = valid.withColumn(
            "signup_date",
            F.to_date("signup_date"),
        )

    if name == "orders":
        valid = valid.withColumn(
            "order_timestamp",
            F.to_timestamp("order_timestamp"),
        )

    valid = valid.cache()
    rejected = rejected.cache()

    try:
        accepted_count = valid.count()
        rejected_count = rejected.count()

        # Write accepted records to Silver.
        (
            valid.write
            .mode("overwrite")
            .parquet(str(settings.SILVER_DIR / name))
        )

        # Write rejected records with error reasons.
        (
            rejected.write
            .mode("overwrite")
            .parquet(str(settings.QUARANTINE_DIR / name))
        )

        total = accepted_count + rejected_count

        quality_pct = (
            round(100 * accepted_count / total, 2)
            if total else 0.0
        )

        print(
            f"{name}: input={total:,}, "
            f"accepted={accepted_count:,}, "
            f"quarantined={rejected_count:,}, "
            f"quality={quality_pct}%"
        )

        return {
            "dataset": name,
            "input_rows": total,
            "accepted_rows": accepted_count,
            "quarantined_rows": rejected_count,
            "quality_pct": quality_pct,
        }

    finally:
        valid.unpersist()
        rejected.unpersist()


def main():
    settings.create_directories()

    spark = create_spark()
    spark.sparkContext.setLogLevel("WARN")

    try:
        reports = []

        # Process parent datasets before child datasets.
        for name in PROCESSING_ORDER:
            reports.append(
                transform_dataset(spark, name)
            )

        report_path = settings.SILVER_DIR / "quality_report"

        (
            spark.createDataFrame(reports)
            .coalesce(1)
            .write.mode("overwrite")
            .json(str(report_path))
        )

        print("\nData quality report:")

        for report in reports:
            print(report)

        print(f"\nReport saved to: {report_path}")
        print("Silver transformation completed successfully.")

    finally:
        spark.stop()


if __name__ == "__main__":
    main()
