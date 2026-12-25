import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]

load_dotenv(PROJECT_ROOT / ".env")


class Settings:
    PROJECT_NAME = os.getenv(
        "PROJECT_NAME", "Retail Conversational Analytics Platform"
    )
    ENVIRONMENT = os.getenv("ENVIRONMENT", "local")
    RANDOM_SEED = int(os.getenv("RANDOM_SEED", "42"))

    CUSTOMER_COUNT = int(os.getenv("CUSTOMER_COUNT", "10000"))
    PRODUCT_COUNT = int(os.getenv("PRODUCT_COUNT", "500"))
    STORE_COUNT = int(os.getenv("STORE_COUNT", "20"))
    ORDER_COUNT = int(os.getenv("ORDER_COUNT", "50000"))
    ORDER_ITEM_COUNT = int(os.getenv("ORDER_ITEM_COUNT", "150000"))

    AWS_REGION = os.getenv("AWS_REGION", "ap-south-1")
    STORAGE_PROVIDER = os.getenv("STORAGE_PROVIDER", "local")

    DATA_DIR = PROJECT_ROOT / "data"
    RAW_DIR = DATA_DIR / "raw"
    BRONZE_DIR = DATA_DIR / "bronze"
    SILVER_DIR = DATA_DIR / "silver"
    GOLD_DIR = DATA_DIR / "gold"
    QUARANTINE_DIR = DATA_DIR / "quarantine"
    INCREMENTAL_DIR = DATA_DIR / "incremental"
    ICEBERG_DIR = DATA_DIR / "iceberg"

    @classmethod
    def create_directories(cls):
        for directory in (
            cls.RAW_DIR,
            cls.BRONZE_DIR,
            cls.SILVER_DIR,
            cls.GOLD_DIR,
            cls.QUARANTINE_DIR,
            cls.INCREMENTAL_DIR,
            cls.ICEBERG_DIR,
        ):
            directory.mkdir(parents=True, exist_ok=True)


settings = Settings()
