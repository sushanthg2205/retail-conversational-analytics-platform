from pyiceberg.catalog import load_catalog

from src.config.settings import settings


CATALOG_NAME = "retail_local"
NAMESPACE = "retail"


def get_catalog():
    iceberg_dir = settings.ICEBERG_DIR.resolve()
    iceberg_dir.mkdir(parents=True, exist_ok=True)

    warehouse_dir = iceberg_dir / "warehouse"
    warehouse_dir.mkdir(parents=True, exist_ok=True)

    database_path = iceberg_dir / "catalog.db"

    return load_catalog(
        CATALOG_NAME,
        **{
            "type": "sql",
            "uri": f"sqlite:///{database_path}",
            "warehouse": warehouse_dir.as_uri(),
        },
    )


def ensure_namespace(catalog):
    namespace = (NAMESPACE,)

    if namespace not in catalog.list_namespaces():
        catalog.create_namespace(namespace)


def table_identifier(name):
    return f"{NAMESPACE}.{name}"
