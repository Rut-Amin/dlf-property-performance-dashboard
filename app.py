import os

import pandas as pd
import plotly.express as px
import snowflake.connector
import streamlit as st
from dotenv import load_dotenv


load_dotenv()

st.set_page_config(
    page_title="DLF Property Performance Dashboard",
    layout="wide"
)

st.title("DLF Property Performance Dashboard")

st.write(
    "This dashboard analyses property performance across occupancy, rental income, "
    "operational cost, net operating income, maintenance activity and data quality."
)


@st.cache_data
def load_csv_data():
    df = pd.read_csv("data/dlf_property.csv")
    df.columns = df.columns.str.lower()
    df["reporting_month"] = pd.to_datetime(df["reporting_month"])
    return df


@st.cache_data
def load_snowflake_data():
    conn = snowflake.connector.connect(
        account=os.getenv("SNOWFLAKE_ACCOUNT"),
        user=os.getenv("SNOWFLAKE_USER"),
        password=os.getenv("SNOWFLAKE_PASSWORD"),
        role=os.getenv("SNOWFLAKE_ROLE"),
        warehouse=os.getenv("SNOWFLAKE_WAREHOUSE"),
        database=os.getenv("SNOWFLAKE_DATABASE"),
        schema=os.getenv("SNOWFLAKE_SCHEMA")
    )

    query = "SELECT * FROM DLF_PROPERTY"

    df = pd.read_sql(query, conn)
    conn.close()

    df.columns = df.columns.str.lower()
    df["reporting_month"] = pd.to_datetime(df["reporting_month"])

    return df


st.sidebar.header("Data Source")

use_snowflake = st.sidebar.toggle("Use Snowflake Data", value=False)

if use_snowflake:
    df = load_snowflake_data()
    st.sidebar.success("Connected to Snowflake")
else:
    df = load_csv_data()
    st.sidebar.info("Using local CSV file")


st.sidebar.header("Filters")

business_units = st.sidebar.multiselect(
    "Business Unit",
    options=sorted(df["dlf_business_unit"].dropna().unique()),
    default=sorted(df["dlf_business_unit"].dropna().unique())
)

cities = st.sidebar.multiselect(
    "City",
    options=sorted(df["city"].dropna().unique()),
    default=sorted(df["city"].dropna().unique())
)

property_status = st.sidebar.multiselect(
    "Property Status",
    options=sorted(df["property_status"].dropna().unique()),
    default=sorted(df["property_status"].dropna().unique())
)

filtered_df = df[
    (df["dlf_business_unit"].isin(business_units)) &
    (df["city"].isin(cities)) &
    (df["property_status"].isin(property_status))
]


tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "Executive Overview",
    "Property Performance",
    "Financial Analysis",
    "Operations & Maintenance",
    "Data Quality"
])


with tab1:
    st.subheader("Executive Overview")

    total_income = filtered_df["rental_income_inr"].sum()
    total_noi = filtered_df["net_operating_income_inr"].sum()
    avg_occupancy = filtered_df["occupancy_rate_pct"].mean()
    avg_profit_margin = filtered_df["profit_margin_pct"].mean()

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Rental Income", f"₹{total_income:,.0f}")
    col2.metric("Total NOI", f"₹{total_noi:,.0f}")
    col3.metric("Average Occupancy", f"{avg_occupancy:.1f}%")
    col4.metric("Average Profit Margin", f"{avg_profit_margin:.1f}%")

    monthly_summary = filtered_df.groupby("reporting_month", as_index=False).agg({
        "rental_income_inr": "sum",
        "operational_cost_inr": "sum",
        "net_operating_income_inr": "sum"
    })

    fig = px.line(
        monthly_summary,
        x="reporting_month",
        y=[
            "rental_income_inr",
            "operational_cost_inr",
            "net_operating_income_inr"
        ],
        title="Monthly Financial Performance"
    )

    st.plotly_chart(fig, use_container_width=True)


with tab2:
    st.subheader("Property Performance")

    property_summary = filtered_df.groupby("property_name", as_index=False).agg({
        "occupancy_rate_pct": "mean",
        "rental_income_inr": "sum",
        "net_operating_income_inr": "sum",
        "profit_margin_pct": "mean",
        "monthly_footfall": "sum"
    })

    top_properties = property_summary.sort_values(
        "net_operating_income_inr",
        ascending=False
    ).head(10)

    fig = px.bar(
        top_properties,
        x="property_name",
        y="net_operating_income_inr",
        title="Top 10 Properties by Net Operating Income"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(
        property_summary.sort_values(
            "net_operating_income_inr",
            ascending=False
        ),
        use_container_width=True
    )


with tab3:
    st.subheader("Financial Analysis")

    financial_summary = filtered_df.groupby("dlf_business_unit", as_index=False).agg({
        "rental_income_inr": "sum",
        "operational_cost_inr": "sum",
        "gross_commercial_income_inr": "sum",
        "net_operating_income_inr": "sum",
        "profit_margin_pct": "mean"
    })

    fig = px.bar(
        financial_summary,
        x="dlf_business_unit",
        y=[
            "rental_income_inr",
            "operational_cost_inr",
            "net_operating_income_inr"
        ],
        barmode="group",
        title="Income, Cost and NOI by Business Unit"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(financial_summary, use_container_width=True)


with tab4:
    st.subheader("Operations & Maintenance")

    operations_summary = filtered_df.groupby("property_name", as_index=False).agg({
        "maintenance_tickets": "sum",
        "open_maintenance_tickets": "sum",
        "energy_usage_kwh": "sum",
        "monthly_footfall": "sum"
    })

    top_maintenance = operations_summary.sort_values(
        "maintenance_tickets",
        ascending=False
    ).head(10)

    fig = px.bar(
        top_maintenance,
        x="property_name",
        y="maintenance_tickets",
        title="Top 10 Properties by Maintenance Tickets"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(
        operations_summary.sort_values(
            "maintenance_tickets",
            ascending=False
        ),
        use_container_width=True
    )


with tab5:
    st.subheader("Data Quality")

    avg_data_quality = filtered_df["data_quality_score_pct"].mean()
    avg_dashboard_adoption = filtered_df["dashboard_adoption_rate_pct"].mean()
    total_records = len(filtered_df)

    col1, col2, col3 = st.columns(3)

    col1.metric("Average Data Quality Score", f"{avg_data_quality:.1f}%")
    col2.metric("Average Dashboard Adoption", f"{avg_dashboard_adoption:.1f}%")
    col3.metric("Records Analysed", f"{total_records:,}")

    data_quality_summary = filtered_df.groupby("property_name", as_index=False).agg({
        "data_quality_score_pct": "mean",
        "dashboard_adoption_rate_pct": "mean",
        "market_research_score": "mean"
    })

    lowest_quality = data_quality_summary.sort_values(
        "data_quality_score_pct",
        ascending=True
    ).head(10)

    fig = px.bar(
        lowest_quality,
        x="property_name",
        y="data_quality_score_pct",
        title="Lowest 10 Properties by Data Quality Score"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(
        data_quality_summary.sort_values(
            "data_quality_score_pct",
            ascending=True
        ),
        use_container_width=True
    )