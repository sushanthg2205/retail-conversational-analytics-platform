import asyncio
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

# Add the project root to Python's import path.
PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.conversation.answer_builder import build_answer  # noqa: E402
from src.conversation.mcp_client import call_analytics_tool  # noqa: E402
from src.conversation.query_router import route_question  # noqa: E402


# --------------------------------------------------
# Page configuration
# --------------------------------------------------

st.set_page_config(
    page_title="Retail Conversational Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


# --------------------------------------------------
# MCP execution
# --------------------------------------------------

async def execute_tool(
    tool_name: str,
    arguments: dict | None = None,
) -> dict:
    """Execute an analytics tool through the MCP server."""
    return await call_analytics_tool(
        tool_name,
        arguments or {},
    )


@st.cache_data(ttl=60, show_spinner=False)
def load_dashboard_data() -> tuple[dict, dict]:
    """Load dashboard KPIs and monthly sales from MCP."""

    async def fetch_data():
        kpis = await execute_tool("get_retail_kpis")
        monthly = await execute_tool("get_monthly_sales")
        return kpis, monthly

    return asyncio.run(fetch_data())


# --------------------------------------------------
# Formatting helpers
# --------------------------------------------------

def safe_number(value) -> float:
    """Convert numeric values safely."""
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


def format_count(value) -> str:
    """Format integer counts."""
    return f"{safe_number(value):,.0f}"


def format_currency(value) -> str:
    """Format monetary values in Indian rupees."""
    return f"₹{safe_number(value):,.2f}"


def get_rows(payload: dict) -> list:
    """Extract rows from an MCP response."""
    if not isinstance(payload, dict):
        return []

    data = payload.get("data", [])

    if isinstance(data, list):
        return data

    if isinstance(data, dict):
        return data.get("data", [])

    return []


# --------------------------------------------------
# Monthly sales preparation
# --------------------------------------------------

def prepare_monthly_data(payload: dict) -> pd.DataFrame:
    """Prepare monthly Cube results for visualization."""

    rows = get_rows(payload)

    if not rows:
        return pd.DataFrame()

    df = pd.DataFrame(rows)

    df = df.rename(
        columns={
            "monthly_sales.month": "Month",
            "monthly_sales.total_orders": "Total Orders",
            "monthly_sales.total_order_value": "Order Value",
            "monthly_sales.average_order_value": "Average Order Value",
        }
    )

    if "Month" not in df.columns:
        return pd.DataFrame()

    df["Month"] = pd.to_datetime(
        df["Month"],
        errors="coerce",
    )

    numeric_columns = [
        "Total Orders",
        "Order Value",
        "Average Order Value",
    ]

    for column in numeric_columns:
        if column in df.columns:
            df[column] = pd.to_numeric(
                df[column],
                errors="coerce",
            ).fillna(0)

    df = df.dropna(subset=["Month"])
    df = df.sort_values("Month")

    return df


# --------------------------------------------------
# Session state
# --------------------------------------------------

if "messages" not in st.session_state:
    st.session_state.messages = []

if "pending_question" not in st.session_state:
    st.session_state.pending_question = None


# --------------------------------------------------
# Sidebar
# --------------------------------------------------

st.sidebar.title("Retail Analytics")

st.sidebar.markdown(
    "Conversational analytics powered by "
    "Cube, MCP, DuckDB and Streamlit."
)

st.sidebar.divider()

st.sidebar.subheader("Dashboard controls")

if st.sidebar.button(
    "Refresh dashboard",
    use_container_width=True,
):
    load_dashboard_data.clear()
    st.rerun()

if st.sidebar.button(
    "Clear chat history",
    use_container_width=True,
):
    st.session_state.messages = []
    st.session_state.pending_question = None
    st.rerun()

st.sidebar.divider()

st.sidebar.subheader("Suggested questions")

suggested_questions = [
    "What are the retail KPIs?",
    "Show monthly sales performance",
    "Show top 5 products",
    "Show category performance",
    "Show store performance",
    "Show customer segment analytics",
    "Show order status distribution",
]

selected_question = st.sidebar.selectbox(
    "Choose a question",
    suggested_questions,
)

if st.sidebar.button(
    "Ask selected question",
    use_container_width=True,
):
    st.session_state.pending_question = selected_question

st.sidebar.divider()

st.sidebar.caption(
    "Local development environment"
)


# --------------------------------------------------
# Main dashboard
# --------------------------------------------------

st.title("Retail Conversational Analytics Platform")

st.caption(
    "Retail business intelligence dashboard with "
    "MCP-powered conversational analytics."
)

try:
    kpi_payload, monthly_payload = load_dashboard_data()

    kpi_rows = get_rows(kpi_payload)

    if kpi_rows:
        kpi = kpi_rows[0]

        total_orders = kpi.get(
            "order_status.total_orders", 0
        )

        total_order_value = kpi.get(
            "order_status.total_order_value", 0
        )

        average_order_value = kpi.get(
            "order_status.average_order_value", 0
        )

        st.subheader("Retail KPI Overview")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Total Orders",
            format_count(total_orders),
        )

        col2.metric(
            "Total Order Value",
            format_currency(total_order_value),
        )

        col3.metric(
            "Average Order Value",
            format_currency(average_order_value),
        )

    else:
        st.warning("No KPI records were returned.")

    st.divider()

    st.subheader("Monthly Order Value")

    monthly_df = prepare_monthly_data(monthly_payload)

    if (
        not monthly_df.empty
        and "Order Value" in monthly_df.columns
    ):
        chart_df = monthly_df.set_index("Month")

        st.line_chart(
            chart_df[["Order Value"]],
            use_container_width=True,
        )

        st.caption(
            "Monthly order value across the available "
            "2024–2025 reporting period."
        )

        with st.expander("View monthly analytics data"):
            display_df = monthly_df.copy()

            display_df["Month"] = (
                display_df["Month"].dt.strftime("%Y-%m")
            )

            st.dataframe(
                display_df,
                use_container_width=True,
                hide_index=True,
            )

    else:
        st.info("No monthly sales data available.")

except (RuntimeError, ValueError, OSError) as exc:
    st.error(
        "Unable to load dashboard data. "
        "Check the Cube service and MCP server."
    )
    st.exception(exc)


# --------------------------------------------------
# Conversational analytics
# --------------------------------------------------

st.divider()

st.subheader("Retail Analytics Assistant")

st.caption(
    "Ask business questions about orders, products, "
    "categories, stores and customer segments."
)

# Display existing conversation history.
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

        if (
            message["role"] == "assistant"
            and "details" in message
        ):
            with st.expander("MCP response details"):
                st.json(message["details"])


# --------------------------------------------------
# Chat input
# --------------------------------------------------

typed_question = st.chat_input(
    "Ask a retail analytics question..."
)

question = (
    typed_question
    or st.session_state.pending_question
)

st.session_state.pending_question = None


# --------------------------------------------------
# Process question
# --------------------------------------------------

if question:
    st.session_state.messages.append(
        {
            "role": "user",
            "content": question,
        }
    )

    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        try:
            with st.spinner("Analyzing retail data..."):
                route = route_question(question)

                if route is None:
                    answer = (
                        "I can help with retail KPIs, monthly "
                        "sales, top products, category performance, "
                        "store performance, customer segments "
                        "and order status. Please ask a question "
                        "about one of these topics."
                    )

                    details = {
                        "status": "unsupported",
                        "question": question,
                    }

                else:
                    payload = asyncio.run(
                        execute_tool(
                            route.tool,
                            route.arguments,
                        )
                    )

                    answer = build_answer(
                        route.tool,
                        payload,
                    )

                    details = {
                        "tool": route.tool,
                        "arguments": route.arguments,
                        "response": payload,
                    }

            st.markdown(answer)

            with st.expander("MCP response details"):
                st.json(details)

            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": answer,
                    "details": details,
                }
            )

        except (RuntimeError, ValueError, OSError) as exc:
            error_message = (
                "Unable to complete the analytics request. "
                "Verify that Cube and the MCP server "
                "are running correctly."
            )

            st.error(error_message)
            st.exception(exc)

            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": error_message,
                }
            )


# --------------------------------------------------
# Project information
# --------------------------------------------------

st.divider()

with st.expander("About this project"):
    st.markdown(
        """
        **Retail Conversational Analytics Platform**

        Architecture:

        - Synthetic retail data generation
        - Bronze, Silver and Gold data layers
        - Apache Iceberg and change data capture
        - DuckDB analytical processing
        - Cube semantic layer
        - Model Context Protocol (MCP)
        - Deterministic natural-language query routing
        - Streamlit dashboard and conversational interface

        The assistant routes supported business questions
        to analytics tools and generates answers using
        actual query results.
        """
    )
