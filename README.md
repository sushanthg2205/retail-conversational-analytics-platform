# Retail Conversational Analytics Platform

An end-to-end, local-first retail data engineering and conversational analytics platform. It transforms synthetic retail operational data into analytics-ready Gold datasets, manages incremental customer changes, exposes business metrics through a semantic layer, and allows users to ask questions in natural language through an MCP-powered analytics application.

## 1. Business Problem

Retail businesses generate large volumes of data across customers, products, stores, orders, and order items.

Business teams need reliable answers to questions such as:

- What is our total order value?
- Which products generate the highest sales?
- Which product categories perform best?
- Which stores have the highest order value?
- How do customer segments compare?
- What is the distribution of order statuses?
- How are monthly sales changing?

Traditional reporting often requires analysts to write SQL queries or manually prepare reports.

This project addresses that problem by building a data platform that processes retail data into reusable analytics datasets and makes those metrics accessible through natural-language questions.

## 2. Solution Architecture

```mermaid
flowchart TD
    A["Synthetic Retail Data"] --> B["Bronze Ingestion"]
    B --> C["Silver Transformations"]
    C --> D["Data Quality and Quarantine"]
    C --> E["Gold Analytics"]
    E --> F["DuckDB"]
    E --> G["Apache Iceberg"]
    F --> H["Cube Semantic Layer"]
    H --> I["MCP Analytics Server"]
    I --> J["Query Router"]
    J --> K["Answer Builder"]
    K --> L["Streamlit Application"]
    M["Customer CDC Events"] --> N["CDC Processing"]
    N --> E
```

### Technology Stack

| Area | Technologies |
|---|---|
| Programming | Python |
| Data processing | Apache Spark (PySpark) |
| Table format | Apache Iceberg |
| Storage and analytics | Parquet, DuckDB |
| Semantic analytics | Cube |
| Conversational integration | Model Context Protocol (MCP) |
| API communication | HTTPX |
| User interface | Streamlit |
| Data generation | Faker |
| Testing | Pytest |
| Code quality | Ruff |
| Containerization | Docker Compose |

The current implementation runs locally. AWS-related dependencies in the requirements file do not mean that AWS services are deployed.

## 3. Data Engineering Pipeline

The platform uses a Medallion-style architecture.

### Bronze Layer

The Bronze layer stores ingested retail datasets.

Datasets include:

- Customers
- Products
- Stores
- Orders
- Order items

Responsibilities:

- Raw data ingestion
- Dataset organization
- Initial persistence in Parquet format

### Silver Layer

The Silver layer prepares data for reliable analytics.

Responsibilities:

- Data validation
- Duplicate and integrity checks
- Invalid record identification
- Quarantine handling
- Quality reporting

Invalid records are separated into quarantine datasets instead of being silently included in analytics.

### Gold Layer

The Gold layer contains business-oriented analytics datasets.

Implemented analytical datasets:

1. Retail KPIs
2. Order status analytics
3. Monthly sales
4. Product performance
5. Category performance
6. Store performance
7. Customer segment analytics
8. Top products

These datasets provide the foundation for Cube semantic models and the conversational analytics interface.

## 4. Apache Iceberg and CDC

### Apache Iceberg

The project includes a local Apache Iceberg implementation using PyIceberg and a SQLite-backed catalog.

Responsibilities include:

- Local catalog management
- Iceberg table creation and loading
- Silver dataset registration
- Table verification

### Change Data Capture

A customer CDC workflow supports:

- Insert events
- Update events
- Delete events
- Event replay protection

This demonstrates how customer changes can be processed incrementally rather than treating every update as a complete data reload.

## 5. Cube Semantic Layer

Cube provides a semantic analytics interface over the Gold datasets.

Seven Cube models are implemented:

- `order_status`
- `monthly_sales`
- `product_performance`
- `category_performance`
- `store_performance`
- `customer_segment_analytics`
- `top_products`

Cube is configured with DuckDB and reads the Gold data through a read-only Docker volume.

Default local API endpoint:

`http://127.0.0.1:4001`

## 6. MCP-Powered Conversational Analytics

The project uses the Model Context Protocol (MCP) to expose analytics operations as callable tools.

Implemented tools:

| MCP Tool | Purpose |
|---|---|
| `get_retail_kpis` | Overall retail KPIs |
| `get_monthly_sales` | Monthly sales and order trends |
| `get_top_products` | Highest-performing products |
| `get_category_performance` | Category-level analytics |
| `get_store_performance` | Store-level analytics |
| `get_customer_segments` | Customer segment comparison |
| `get_order_status` | Order status distribution |

### Query Processing Flow

1. A user enters a business question.
2. The query router identifies the supported analytics intent.
3. The router selects an MCP analytics tool.
4. The MCP client communicates with the local MCP server.
5. The MCP server queries Cube.
6. Cube retrieves the requested analytical data.
7. The answer builder formats the results.
8. Streamlit displays the response.

The current query router supports predefined analytics intents. It is not a general-purpose natural-language SQL generator.

## 7. Example Questions

The application supports questions such as:

```text
What are the overall retail KPIs?

Show top 5 products

Show top 3 categories

Show top 5 stores

Compare customer segments

Show order status distribution

Show monthly sales trends
```

Unsupported questions are rejected instead of being interpreted as analytics requests.

## 8. Project Structure

```text
Retail-Conversational-Analytics-Platform/
│
├── app/
│   └── streamlit_app.py
│
├── cube/
│   ├── compose.yaml
│   └── model/
│       └── cubes/
│           ├── category_performance.yml
│           ├── customer_segment_analytics.yml
│           ├── monthly_sales.yml
│           ├── order_status.yml
│           ├── product_performance.yml
│           ├── store_performance.yml
│           └── top_products.yml
│
├── data/
│   ├── raw/
│   ├── bronze/
│   ├── silver/
│   ├── gold/
│   ├── quarantine/
│   ├── incremental/
│   └── iceberg/
│
├── scripts/
│   └── test_conversation.py
│
├── src/
│   ├── cdc/
│   ├── config/
│   ├── conversation/
│   ├── generators/
│   ├── gold/
│   ├── iceberg/
│   ├── ingestion/
│   ├── mcp_server/
│   └── transformations/
│
├── tests/
│
├── requirements.txt
├── pytest.ini
└── README.md
```

## 9. Local Setup

### Prerequisites

- Python 3.11
- Docker and Docker Compose
- Java runtime compatible with the installed Py
