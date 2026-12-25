import pyarrow as pa
import pyarrow.dataset as ds

from src.config.settings import settings
from src.iceberg.catalog import (
    get_catalog,
    ensure_namespace,
    table_identifier,
)
from src.transformations.silver_transformations import (
    PROCESSING_ORDER,
)


def normalize_arrow_schema(table):
    """
    Normalize timestamp precision to microseconds
    for Iceberg compatibility.
    """
    fields = []

    for field in table.schema:
        dtype = field.type

        if pa.types.is_timestamp(dtype):
            dtype = pa.timestamp(
                "us",
                tz=dtype.tz,
            )

        fields.append(
            pa.field(
                field.name,
                dtype,
                nullable=field.nullable,
                metadata=field.metadata,
            )
        )

    schema = pa.schema(fields)

    return table.cast(schema, safe=True)


def read_silver(name):
    source = settings.SILVER_DIR / name

    if not source.exists():
        raise FileNotFoundError(
            f"Silver dataset not found: {source}"
        )

    table = ds.dataset(
        str(source),
        format="parquet",
    ).to_table()

    return normalize_arrow_schema(table)


def load_table(catalog, name):
    identifier = table_identifier(name)

    arrow_table = read_silver(name)
    source_count = arrow_table.num_rows

    if catalog.table_exists(identifier):
        existing_table = catalog.load_table(identifier)

        existing_count = (
            existing_table.scan().to_arrow().num_rows
        )

        if existing_count != source_count:
            raise RuntimeError(
                f"{identifier} already exists with "
                f"{existing_count} rows, but Silver has "
                f"{source_count}. No data was overwritten. "
                "Investigate before reloading."
            )

        print(
            f"SKIPPED: {identifier} "
            f"({existing_count:,} rows already exist)"
        )

        return

    iceberg_table = catalog.create_table(
        identifier=identifier,
        schema=arrow_table.schema,
    )

    if source_count > 0:
        iceberg_table.append(arrow_table)

    loaded_count = (
        iceberg_table.scan().to_arrow().num_rows
    )

    if loaded_count != source_count:
        raise RuntimeError(
            f"Row count mismatch for {identifier}: "
            f"Silver={source_count}, "
            f"Iceberg={loaded_count}"
        )

    print(
        f"CREATED: {identifier} | "
        f"Silver={source_count:,} | "
        f"Iceberg={loaded_count:,}"
    )


def main():
    catalog = get_catalog()
    ensure_namespace(catalog)

    print("\nLoading Silver datasets into Iceberg...\n")

    for name in PROCESSING_ORDER:
        load_table(catalog, name)

    print("\nIceberg loading completed successfully.")


if __name__ == "__main__":
    main()
