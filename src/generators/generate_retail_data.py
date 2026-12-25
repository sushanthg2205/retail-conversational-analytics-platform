import random
from datetime import datetime, timedelta

import pandas as pd
from faker import Faker

from src.config.settings import settings


CATEGORIES = [
    "Electronics",
    "Fashion",
    "Home & Kitchen",
    "Beauty",
    "Groceries",
    "Sports",
    "Accessories",
    "Furniture",
]

CITIES = [
    "Hyderabad", "Bengaluru", "Mumbai", "Delhi",
    "Chennai", "Pune", "Kolkata", "Ahmedabad",
]

PRICE_RANGES = {
    "Electronics": (1500, 75000),
    "Fashion": (300, 5000),
    "Home & Kitchen": (250, 12000),
    "Beauty": (150, 3500),
    "Groceries": (30, 1500),
    "Sports": (250, 9000),
    "Accessories": (150, 4500),
    "Furniture": (2000, 50000),
}


def save_csv(name, records):
    path = settings.RAW_DIR / f"{name}.csv"
    df = pd.DataFrame(records)
    df.to_csv(path, index=False)
    print(f"{name}: {len(df):,} rows -> {path}")


def generate_data():
    settings.create_directories()

    rng = random.Random(settings.RANDOM_SEED)
    fake = Faker("en_IN")
    fake.seed_instance(settings.RANDOM_SEED)

    if min(
        settings.CUSTOMER_COUNT,
        settings.PRODUCT_COUNT,
        settings.STORE_COUNT,
        settings.ORDER_COUNT,
    ) <= 0:
        raise ValueError("Dataset counts must be positive.")

    if settings.ORDER_ITEM_COUNT < settings.ORDER_COUNT:
        raise ValueError("Each order must have at least one item.")

    start = datetime(2024, 1, 1)
    end = datetime(2025, 12, 31, 23, 59, 59)
    seconds = int((end - start).total_seconds())

    def random_date():
        return start + timedelta(seconds=rng.randint(0, seconds))

    customers = []
    for i in range(1, settings.CUSTOMER_COUNT + 1):
        customers.append({
            "customer_id": i,
            "customer_name": fake.name(),
            "city": rng.choice(CITIES),
            "customer_segment": rng.choice(
                ["Regular", "Premium", "VIP"]
            ),
            "signup_date": (
                start - timedelta(days=rng.randint(1, 730))
            ).date().isoformat(),
        })

    products = []
    for i in range(1, settings.PRODUCT_COUNT + 1):
        category = rng.choice(CATEGORIES)
        low, high = PRICE_RANGES[category]
        products.append({
            "product_id": i,
            "product_name": f"{category} Item {i:04d}",
            "category": category,
            "unit_price": round(rng.uniform(low, high), 2),
        })

    stores = []
    for i in range(1, settings.STORE_COUNT + 1):
        city = CITIES[(i - 1) % len(CITIES)]
        stores.append({
            "store_id": i,
            "store_name": f"Retail Store {i:02d}",
            "city": city,
            "store_type": rng.choice(["Retail", "Outlet"]),
        })

    orders = []
    items = []
    item_id = 1

    base_items, extra_items = divmod(
        settings.ORDER_ITEM_COUNT, settings.ORDER_COUNT
    )

    for order_id in range(1, settings.ORDER_COUNT + 1):
        order_date = random_date()
        count = base_items + (1 if order_id <= extra_items else 0)

        status = rng.choices(
            ["Delivered", "Shipped", "Pending", "Cancelled"],
            weights=[75, 10, 10, 5],
            k=1,
        )[0]

        total = 0
        for _ in range(count):
            product = rng.choice(products)
            quantity = rng.randint(1, 4)
            discount = rng.choice([0, 5, 10, 15])
            price = product["unit_price"]
            amount = round(
                quantity * price * (1 - discount / 100), 2
            )

            items.append({
                "order_item_id": item_id,
                "order_id": order_id,
                "product_id": product["product_id"],
                "quantity": quantity,
                "unit_price": price,
                "discount_pct": discount,
                "line_amount": amount,
            })
            total += amount
            item_id += 1

        orders.append({
            "order_id": order_id,
            "customer_id": rng.randint(1, settings.CUSTOMER_COUNT),
            "store_id": rng.randint(1, settings.STORE_COUNT),
            "order_timestamp": order_date.isoformat(),
            "order_status": status,
            "payment_method": rng.choice(
                ["UPI", "Card", "Cash", "Net Banking"]
            ),
            "order_total": round(total, 2),
        })

    save_csv("customers", customers)
    save_csv("products", products)
    save_csv("stores", stores)
    save_csv("orders", orders)
    save_csv("order_items", items)

    print("\nRetail data generation completed successfully.")


if __name__ == "__main__":
    generate_data()
