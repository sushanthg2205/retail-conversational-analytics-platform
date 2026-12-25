import json
from pathlib import Path

from src.config.settings import settings


def generate_events():
    output_dir = settings.INCREMENTAL_DIR / "customers"
    output_dir.mkdir(parents=True, exist_ok=True)

    events = [
        {
            "event_id": "CUST_EVT_001",
            "operation": "INSERT",
            "customer_id": 10001,
            "customer_name": "Arjun Sharma",
            "city": "Hyderabad",
            "customer_segment": "VIP",
            "signup_date": "2026-12-25",
            "batch_id": "cdc_batch_001",
            "ingested_at": "2026-12-25T12:00:00",
            "source_file": "customer_cdc.jsonl"
        },
        {
            "event_id": "CUST_EVT_002",
            "operation": "UPDATE",
            "customer_id": 2,
            "customer_name": "Udant Dewan",
            "city": "Hyderabad",
            "customer_segment": "VIP",
            "signup_date": "2023-08-11",
            "batch_id": "cdc_batch_001",
            "ingested_at": "2026-12-25T12:01:00",
            "source_file": "customer_cdc.jsonl"
        },
        {
            "event_id": "CUST_EVT_003",
            "operation": "DELETE",
            "customer_id": 3
        }
    ]

    output_file = output_dir / "customer_cdc.jsonl"

    with output_file.open("w", encoding="utf-8") as file:
        for event in events:
            file.write(json.dumps(event) + "\n")

    print(f"Generated {len(events)} CDC events")
    print(f"File: {output_file}")


if __name__ == "__main__":
    generate_events()
