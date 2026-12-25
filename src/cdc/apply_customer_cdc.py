import json
import sqlite3
from datetime import date, datetime

import pyarrow as pa
from pyiceberg.expressions import EqualTo

from src.config.settings import settings
from src.iceberg.catalog import get_catalog


TABLE_NAME = "retail.customers"


def get_ledger():
    ledger_path = settings.INCREMENTAL_DIR / "cdc_ledger.db"
    ledger_path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(str(ledger_path))

    connection.execute("""
        CREATE TABLE IF NOT EXISTS processed_events (
            event_id TEXT PRIMARY KEY,
            operation TEXT NOT NULL,
            customer_id INTEGER NOT NULL,
            processed_at TEXT NOT NULL
        )
    """)

    connection.commit()
    return connection


def already_processed(connection, event_id):
    result = connection.execute(
        """
        SELECT event_id
        FROM processed_events
        WHERE event_id = ?
        """,
        (event_id,)
    ).fetchone()

    return result is not None


def record_event(connection, event):
    connection.execute(
        """
        INSERT INTO processed_events (
            event_id, operation, customer_id, processed_at
        )
        VALUES (?, ?, ?, ?)
        """,
        (
            event["event_id"],
            event["operation"],
            event["customer_id"],
            datetime.utcnow().isoformat()
        )
    )

    connection.commit()


def build_customer_row(event):
    return {
        "customer_id": int(event["customer_id"]),
        "customer_name": event["customer_name"],
        "city": event["city"],
        "customer_segment": event["customer_segment"],
        "signup_date": date.fromisoformat(event["signup_date"]),
        "batch_id": event["batch_id"],
        "ingested_at": datetime.fromisoformat(event["ingested_at"]),
        "source_file": event["source_file"]
    }


def apply_event(table, connection, event):
    event_id = event["event_id"]
    operation = event["operation"].upper()
    customer_id = int(event["customer_id"])

    if already_processed(connection, event_id):
        print(f"SKIPPED: {event_id} already processed")
        return

    if operation in ("INSERT", "UPDATE"):
        row = build_customer_row(event)

        arrow_schema = table.scan(limit=1).to_arrow().schema

        incoming = pa.Table.from_pylist(
            [row],
            schema=arrow_schema
        )

        table.upsert(
            incoming,
            join_cols=["customer_id"]
        )

    elif operation == "DELETE":
        table.delete(
            delete_filter=EqualTo("customer_id", customer_id)
        )

    else:
        raise ValueError(f"Unsupported operation: {operation}")

    record_event(connection, event)

    print(
        f"APPLIED: {event_id} | "
        f"{operation} | customer_id={customer_id}"
    )


def run_cdc():
    input_file = (
        settings.INCREMENTAL_DIR
        / "customers"
        / "customer_cdc.jsonl"
    )

    if not input_file.exists():
        raise FileNotFoundError(
            f"CDC input file not found: {input_file}"
        )

    catalog = get_catalog()
    table = catalog.load_table(TABLE_NAME)

    connection = get_ledger()

    print("Processing customer CDC events...\n")

    try:
        with input_file.open("r", encoding="utf-8") as file:
            for line in file:
                if line.strip():
                    event = json.loads(line)
                    apply_event(table, connection, event)
    finally:
        connection.close()

    print("\nCustomer CDC processing completed.")


if __name__ == "__main__":
    run_cdc()
