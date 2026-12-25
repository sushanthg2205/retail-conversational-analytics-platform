
# Retail Conversational Analytics Platform

An end-to-end local retail data engineering and conversational analytics platform that transforms synthetic retail data into trusted analytics using a lakehouse architecture, Apache Iceberg, DuckDB, Cube, and an MCP-powered conversational interface.

## 1. Business Problem

Retail businesses generate large volumes of data across customers, products, stores, orders, and order items. Analyzing this data can be difficult when information is spread across multiple datasets.

This project addresses that problem by building a data platform that:

- Ingests retail data into a Bronze layer.
- Cleans and validates data in a Silver layer.
- Creates business-ready Gold analytics datasets.
- Supports incremental customer changes through CDC.
- Provides reliable analytics through a semantic layer.
- Allows users to ask business questions in natural language.

## 2. Architecture

```mermaid
flowchart TD
    A[Synthetic Retail Data] --> B[Bronze Ingestion]
    B --> C[Bronze Layer]
    C --> D[Silver Transformation]
    D --> E[Data Quality and Quarantine]
    E --> F[Silver Layer]
    F --> G[Apache Iceberg Tables]
    F --> H[Gold Analytics]
    H --> I[DuckDB]
    H --> J[Cube Semantic Layer]
    J --> K[MCP Analytics Server]
    K --> L[Conversational Query Engine]
    L --> M[Streamlit Dashboard]
    N[Customer CDC Events] --> O[CDC Processing]
    O --> F
```

## 3. Technology Stack

| Area | Technologies |
|---|---|
| Programming | Python 3.11 |
| Data processing | Apache Spark, PySpark |
| Storage format | Parquet |
| Lakehouse tables | Apache Iceberg, PyIceberg |
| Analytics | DuckDB, SQL |
| Semantic layer | Cube |
| AI integration protocol | Model Context Protocol (MCP) |
| Dashboard | Streamlit |
| Data quality | Pytest, custom validation |
| Code quality | Ruff |
| Containerization | Docker Compose |
| Version control | Git, GitHub |

## 4. Synthetic Retail Dataset

The project generates reproducible synthetic retail data.

| Dataset | Records |
|---|---:|
| Customers | 10,000 |
| Products | 500 |
| Stores | 20 |
| Orders | 50,000 |
| Order items | 150,000 |

The generator uses a fixed random seed to make local testing reproducible.

## 5. Bronze Layer

The Bronze layer stores ingested source data in its original form.

Key responsibilities:

- Batch-based ingestion.
- Source file tracking.
- Ingestion metadata.
- Raw data preservation.

## 6. Silver Layer

The Silver layer applies data cleaning and validation.

Key responsibilities:

- Schema and data type validation.
- Duplicate and missing-value checks.
- Referential integrity checks.
- Invalid record quarantine.
- Accepted and rejected row tracking.
- Quality reports for each dataset.

## 7. Apache Iceberg Integration

The project loads Silver datasets into local Apache Iceberg tables using PyIceberg and a SQLite-backed catalog.

Tables include:

- customers
- products
- stores
- orders
- order_items

The local catalog and warehouse allow table operations without a cloud account.

## 8. Gold Analytics Layer

The Gold layer creates analytics-ready datasets for business reporting.

| Dataset | Purpose |
|---|---|
| retail_kpis | Overall retail KPIs |
| monthly_sales | Monthly sales trends |
| product_performance | Product-level performance |
| category_performance | Category-level performance |
| store_performance | Store-level performance |
| customer_segment_analytics | Customer segment analysis |
| top_products | Best-performing products |
| order_status | Order status distribution |

Order reconciliation checks compare order totals against order-item totals and identify missing, mismatched, or orphan records.



## 9. Local Setup

### Prerequisites

- Python 3.11
- Docker and Docker Compose
- Java runtime compatible with PySpark 3.5.7
- Git
- WSL Ubuntu or Linux environment

### Step 1: Clone the repository

Replace `retail-conversational-analytics-platform` with your actual GitHub repository name.

```bash
git clone https://github.com/sushanthg2205/retail-conversational-analytics-platform.git
cd retail-conversational-analytics-platform
```

### Step 2: Create and activate the virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Step 3: Install dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### Step 4: Start the Cube semantic layer

```bash
docker compose -f cube/compose.yaml up -d
docker ps
```

Cube API is exposed locally at:

`http://localhost:4001`

### Step 5: Generate synthetic retail data

```bash
python -m src.generators.generate_retail_data
```

### Step 6: Run Bronze ingestion

```bash
python -m src.ingestion.bronze_ingestion
```

### Step 7: Run Silver transformations

```bash
python -m src.transformations.silver_transformations
```

### Step 8: Load Silver datasets into Iceberg

```bash
python -m src.iceberg.load_silver
python -m src.iceberg.verify_tables
```

### Step 9: Build Gold analytics

```bash
python -m src.gold.build_gold
python -m src.gold.reconcile_orders
python -m src.gold.validate_gold
```

### Step 10: Apply customer CDC events

```bash
python -m src.cdc.generate_events
python -m src.cdc.apply_customer_cdc
```

### Step 11: Launch the Streamlit application

```bash
streamlit run app/streamlit_app.py
```

Open the dashboard at:

`http://localhost:8501`

### Step 12: Run tests and code quality checks

```bash
pytest -q
ruff check .
python scripts/test_conversation.py
```

## 10. Conversational Analytics

The MCP-powered conversational interface exposes retail analytics tools through a semantic layer.

Example questions:

- What are the overall retail KPIs?
- Show the top five products by sales.
- Which product categories perform best?
- Compare store performance.
- Show customer segment analytics.
- What is the order status distribution?
- Show monthly sales performance.

The query router identifies supported retail questions and rejects unsupported requests instead of fabricating analytics.

## 11. Verified Project Results

The local project validation produced the following results:

| Validation | Result |
|---|---:|
| Customers generated | 10,000 |
| Products generated | 500 |
| Stores generated | 20 |
| Orders generated | 50,000 |
| Order items generated | 150,000 |
| Total source records | 210,520 |
| Silver dataset quality | 100% |
| Iceberg tables verified | 5 |
| Gold validation checks | 11 passed |
| Automated tests | 130 passed |
| Ruff lint checks | Passed |
| Supported conversational queries | 7 successful |

### Sample business metrics

- Total orders: 50,000
- Total order value: ₹3,61,46,83,121.97
- Average order value: ₹72,293.66

**Important:** These results are from reproducible synthetic data and a local development environment. The project is not presented as a deployed AWS production platform.



## 12. Engineering Highlights

- Built a complete Bronze, Silver, and Gold data pipeline.
- Implemented data quality validation and quarantine handling.
- Integrated Apache Iceberg with a local SQLite catalog.
- Implemented customer Change Data Capture (CDC) with event replay protection.
- Built reconciliation checks for order and order-item totals.
- Developed reusable analytics tools using MCP.
- Integrated Cube as a semantic analytics layer.
- Built a Streamlit conversational analytics dashboard.
- Added automated tests for data processing, analytics, and query routing.

## 13. Future Improvements

- Add real-time retail event ingestion with Kafka.
- Introduce role-based access control.
- Add more advanced forecasting and anomaly detection.
- Integrate a production-grade cloud storage platform.
- Add an LLM-based natural language analytics layer.

## 14. Resume Project Description

**Retail Conversational Analytics Platform | Python, PySpark, Apache Iceberg, DuckDB, Cube, MCP, Streamlit**

- Developed a local retail lakehouse processing 210,520 synthetic records across customers, products, stores, orders, and order items.
- Implemented Bronze/Silver/Gold data pipelines with data quality validation, quarantine handling, and order reconciliation.
- Integrated Apache Iceberg using a local SQLite catalog and implemented customer CDC with event replay protection.
- Built a Cube semantic layer and MCP analytics server to expose reusable business analytics tools.
- Developed a Streamlit conversational dashboard supporting seven retail analytics query types.
- Achieved 130 passing automated tests and clean Ruff code quality checks.

---

## License

This project is intended for educational and portfolio demonstration purposes.
