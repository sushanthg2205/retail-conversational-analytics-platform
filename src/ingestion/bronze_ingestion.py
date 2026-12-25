from datetime import datetime, timezone
from uuid import uuid4

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import (
    StructType,
    StructField,
    IntegerType,
    DoubleType,
    StringType,
)

from src.config.settings import settings


SCHEMAS = {
    "customers": StructType([
        StructField("customer_id", IntegerType()),
        StructField("customer_name", StringType()),
        StructField("city", StringType()),
        StructField("customer_segment", StringType()),
        StructField("signup_date", StringType()),
    ]),
    "products": StructType([
        StructField("product_id", IntegerType()),
        StructField("product_name", StringType()),
        StructField("category", StringType()),
        StructField("unit_price", DoubleType()),
    ]),
    "stores": StructType([
        StructField("store_id", IntegerType()),
        StructField("store_name", StringType()),
        StructField("city", StringType()),
        StructField("store_type", StringType()),
    ]),
    "orders": StructType([
        StructField("order_id", IntegerType()),
        StructField("customer_id", IntegerType()),
        StructField("store_id", IntegerType()),
        StructField("order_timestamp", StringType()),
        StructField("order_status", StringType()),
        StructField("payment_method", StringType()),
        StructField("order_total", DoubleType()),
    ]),
    "order_items": StructType([
        StructField("order_item_id", IntegerType()),
        StructField("order_id", IntegerType()),
        StructField("product_id", IntegerType()),
        StructField("quantity", IntegerType()),
        StructField("unit_price", DoubleType()),
        StructField("discount_pct", IntegerType()),
        StructField("line_amount", DoubleType()),
    ]),
}


def create_spark():
    return (
        SparkSession.builder
        .appName("RetailBronzeIngestion")
        .master("local[2]")
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.driver.memory", "1g")
        .config("spark.sql.session.timeZone", "UTC")
        .getOrCreate()
    )


def ingest_dataset(spark, name, schema, batch_id, timestamp):
    source = settings.RAW_DIR / f"{name}.csv"
    target = settings.BRONZE_DIR / name

    if not source.exists():
        raise FileNotFoundError(f"Missing input: {source}")

    df = (
        spark.read
        .option("header", True)
        .option("mode", "FAILFAST")
        .option("enforceSchema", False)
        .schema(schema)
        .csv(str(source))
    )

    df = (
        df.withColumn("batch_id", F.lit(batch_id))
        .withColumn(
            "ingested_at",
            F.to_timestamp(F.lit(timestamp)),
        )
        .withColumn("source_file", F.lit(source.name))
    )

    row_count = df.count()

    if row_count == 0:
        raise ValueError(f"Empty dataset: {name}")

    (
        df.write
        .mode("overwrite")
        .parquet(str(target))
    )

    print(f"{name}: {row_count:,} rows -> {target}")
    return row_count


def main():
    settings.create_directories()

    now = datetime.now(timezone.utc)
    batch_id = f"bronze_{now:%Y%m%d_%H%M%S}_{uuid4().hex[:8]}"
    timestamp = now.strftime("%Y-%m-%d %H:%M:%S")

    spark = create_spark()
    spark.sparkContext.setLogLevel("WARN")

    try:
        total = 0

        for name, schema in SCHEMAS.items():
            total += ingest_dataset(
                spark, name, schema, batch_id, timestamp
            )

        print(f"\nBatch ID: {batch_id}")
        print(f"Total ingested rows: {total:,}")
        print("Bronze ingestion completed successfully.")
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
