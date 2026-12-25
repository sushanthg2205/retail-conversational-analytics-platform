from src.config.settings import settings
from src.iceberg.catalog import (
    get_catalog,
    NAMESPACE,
    table_identifier,
)
from src.iceberg.load_silver import read_silver
from src.transformations.silver_transformations import (
    PROCESSING_ORDER,
)


def main():
    catalog = get_catalog()

    print("\nRegistered Iceberg tables:")

    for identifier in catalog.list_tables((NAMESPACE,)):
        print(" -", ".".join(identifier))

    print("\nTable verification:\n")

    total_rows = 0
    failures = []

    for name in PROCESSING_ORDER:
        identifier = table_identifier(name)

        if not catalog.table_exists(identifier):
            failures.append(f"Missing table: {identifier}")
            continue

        table = catalog.load_table(identifier)

        silver_count = read_silver(name).num_rows
        iceberg_count = table.scan().to_arrow().num_rows

        snapshot = table.current_snapshot()

        snapshot_id = (
            snapshot.snapshot_id
            if snapshot is not None
            else None
        )

        matched = silver_count == iceberg_count
        status = "PASS" if matched else "FAIL"

        print(f"Table: {identifier}")
        print(f"  Silver rows:  {silver_count:,}")
        print(f"  Iceberg rows: {iceberg_count:,}")
        print(f"  Snapshot ID:  {snapshot_id}")
        print(f"  Location:     {table.location()}")
        print(f"  Status:       {status}")
        print()

        total_rows += iceberg_count

        if not matched:
            failures.append(
                f"Row count mismatch: {identifier}"
            )

        if iceberg_count > 0 and snapshot is None:
            failures.append(
                f"Missing snapshot: {identifier}"
            )

    if failures:
        print("Verification failed:")

        for failure in failures:
            print(" -", failure)

        raise SystemExit(1)

    print(f"Total verified rows: {total_rows:,}")
    print("All Iceberg tables verified successfully.")
    print(f"Catalog directory: {settings.ICEBERG_DIR}")


if __name__ == "__main__":
    main()
