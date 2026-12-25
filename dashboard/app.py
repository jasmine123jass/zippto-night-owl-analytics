
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path


# PAGE CONFIGURATION


st.set_page_config(
    page_title="Zippto Night Owl Analytics",
    page_icon="",
    layout="wide"
)

st.title("ZIPPTO NIGHT OWL")
st.subheader("Late-Night Order Profitability & Business Intelligence")
st.caption("Data period: 28 September – 22 November 2026")

# LOAD DATA


ROOT = Path(__file__).resolve().parent.parent

@st.cache_data
def load_data():
    orders = pd.read_csv(
        ROOT / "data/processed/order_economics.csv"
    )

    assignments = pd.read_csv(
        ROOT / "data/processed/experiment_assignment.csv"
    )

    orders["created_at_ist"] = pd.to_datetime(
        orders["created_at_ist"], utc=True
    ).dt.tz_convert("Asia/Kolkata")

    orders["order_date_ist"] = pd.to_datetime(
        orders["order_date_ist"]
    )

    orders["hour"] = orders["created_at_ist"].dt.hour

    orders["hour_type"] = orders["is_night"].map({
        True: "Night (12 AM–4 AM)",
        False: "Day (4 AM–12 AM)"
    })

    orders["on_time"] = (
        orders["delivered_minutes"]
        <= orders["promised_minutes"]
    )

    orders["week"] = (
        (orders["order_date_ist"] -
         pd.Timestamp("2026-09-28")).dt.days // 7 + 1
    )

    orders = orders.merge(
        assignments[["customer_id", "experiment_group"]],
        on="customer_id",
        how="left"
    )

    return orders


df = load_data()

# SIDEBAR FILTERS


st.sidebar.title("Dashboard Filters")

cities = sorted(df["city"].dropna().unique())

selected_cities = st.sidebar.multiselect(
    "Select City",
    cities,
    default=cities
)

hour_options = [
    "All",
    "Night (12 AM–4 AM)",
    "Day (4 AM–12 AM)"
]

selected_hour = st.sidebar.selectbox(
    "Hour Category",
    hour_options
)

weeks = sorted(df["week"].dropna().unique())

selected_weeks = st.sidebar.multiselect(
    "Select Weeks",
    weeks,
    default=weeks,
    format_func=lambda x: f"Week {int(x)}"
)

experiment_options = [
    "All",
    "control",
    "free_delivery"
]

selected_experiment = st.sidebar.selectbox(
    "Experiment Group",
    experiment_options
)

min_date = df["order_date_ist"].min().date()
max_date = df["order_date_ist"].max().date()

selected_dates = st.sidebar.date_input(
    "Select Date Range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)
# APPLY FILTERS


filtered = df[
    df["city"].isin(selected_cities)
    & df["week"].isin(selected_weeks)
].copy()

if selected_hour != "All":
    filtered = filtered[
        filtered["hour_type"] == selected_hour
    ]

if selected_experiment != "All":
    filtered = filtered[
        filtered["experiment_group"] == selected_experiment
    ]

if len(selected_dates) == 2:
    start_date, end_date = selected_dates

    filtered = filtered[
        filtered["order_date_ist"].dt.date.between(
            start_date, end_date
        )
    ]

if filtered.empty:
    st.warning("No orders found for the selected filters.")
    st.stop()

# KPI CALCULATIONS


total_orders = filtered["order_id"].nunique()

total_gmv = filtered["gmv"].sum()

aov = (
    total_gmv / total_orders
    if total_orders else 0
)

total_margin = filtered[
    "order_contribution_margin"
].sum()

margin_per_order = (
    total_margin / total_orders
    if total_orders else 0
)

on_time_pct = filtered["on_time"].mean() * 100

customer_orders = filtered.groupby(
    "customer_id"
)["order_id"].nunique()

repeat_rate = (
    (customer_orders >= 2).sum()
    / len(customer_orders) * 100
    if len(customer_orders) else 0
)

# KPI DISPLAY

st.markdown("## Business Performance Overview")

c1, c2, c3 = st.columns(3)

c1.metric("Total Orders", f"{total_orders:,}")
c2.metric("Gross GMV", f"₹{total_gmv:,.0f}")
c3.metric("Average Order Value", f"₹{aov:,.2f}")

c4, c5, c6 = st.columns(3)

c4.metric(
    "Total Contribution Margin",
    f"₹{total_margin:,.0f}"
)

c5.metric(
    "Margin per Order",
    f"₹{margin_per_order:,.2f}"
)

c6.metric(
    "On-Time Delivery",
    f"{on_time_pct:.2f}%"
)

st.metric(
    "Repeat Customer Rate",
    f"{repeat_rate:.2f}%"
)

st.divider()

# NIGHT VS DAY ANALYSIS

st.markdown("## 1. Night vs Day Performance")

comparison = filtered.groupby("hour_type").agg(
    orders=("order_id", "nunique"),
    gmv=("gmv", "sum"),
    margin=("order_contribution_margin", "sum"),
    on_time=("on_time", "mean")
).reset_index()

comparison["margin_per_order"] = (
    comparison["margin"] / comparison["orders"]
)

left, right = st.columns(2)

with left:
    fig = px.bar(
        comparison,
        x="hour_type",
        y="orders",
        color="hour_type",
        title="Orders: Night vs Day",
        text_auto=True
    )
    st.plotly_chart(fig, use_container_width=True)

with right:
    fig = px.bar(
        comparison,
        x="hour_type",
        y="margin_per_order",
        color="hour_type",
        title="Contribution Margin per Order",
        text_auto=".2f"
    )
    fig.add_hline(y=0, line_dash="dash")
    st.plotly_chart(fig, use_container_width=True)

st.dataframe(
    comparison.round(2),
    use_container_width=True,
    hide_index=True
)

st.divider()


# CITY PROFITABILITY

st.markdown("## 2. City-wise Profitability")

city_data = filtered.groupby("city").agg(
    orders=("order_id", "nunique"),
    gmv=("gmv", "sum"),
    total_margin=("order_contribution_margin", "sum"),
    refunds=("refunded_gmv", "sum")
).reset_index()

city_data["margin_per_order"] = (
    city_data["total_margin"] / city_data["orders"]
)

left, right = st.columns(2)

with left:
    fig = px.bar(
        city_data.sort_values("total_margin"),
        x="city",
        y="total_margin",
        color="total_margin",
        title="Total Contribution Margin by City",
        text_auto=".2s"
    )
    fig.add_hline(y=0, line_dash="dash")
    st.plotly_chart(fig, use_container_width=True)

with right:
    fig = px.bar(
        city_data.sort_values("margin_per_order"),
        x="city",
        y="margin_per_order",
        color="margin_per_order",
        title="Margin per Order by City",
        text_auto=".2f"
    )
    fig.add_hline(y=0, line_dash="dash")
    st.plotly_chart(fig, use_container_width=True)

st.dataframe(
    city_data.round(2),
    use_container_width=True,
    hide_index=True
)

st.divider()

# WEEKLY TREND


st.markdown("## 3. Weekly Order Trends")

weekly = filtered.groupby(
    ["week", "hour_type"]
).agg(
    orders=("order_id", "nunique"),
    margin=("order_contribution_margin", "sum")
).reset_index()

fig = px.line(
    weekly,
    x="week",
    y="orders",
    color="hour_type",
    markers=True,
    title="Weekly Orders: Night vs Day"
)

st.plotly_chart(fig, use_container_width=True)

fig = px.line(
    weekly,
    x="week",
    y="margin",
    color="hour_type",
    markers=True,
    title="Weekly Contribution Margin"
)

fig.add_hline(y=0, line_dash="dash")

st.plotly_chart(fig, use_container_width=True)

st.divider()

# HOURLY ANALYSIS

st.markdown("## 4. Hourly Order Analysis")

hourly = filtered.groupby("hour").agg(
    orders=("order_id", "nunique"),
    margin=("order_contribution_margin", "mean")
).reset_index()

fig = px.bar(
    hourly,
    x="hour",
    y="orders",
    title="Orders by Hour",
    labels={"hour": "Hour of Day"}
)

st.plotly_chart(fig, use_container_width=True)

fig = px.line(
    hourly,
    x="hour",
    y="margin",
    markers=True,
    title="Average Contribution Margin by Hour"
)

fig.add_hline(y=0, line_dash="dash")

st.plotly_chart(fig, use_container_width=True)

st.divider()

# EXPERIMENT ANALYSIS

st.markdown("## 5. Free Delivery Experiment")

experiment = filtered.groupby(
    "experiment_group"
).agg(
    orders=("order_id", "nunique"),
    customers=("customer_id", "nunique"),
    gmv=("gmv", "sum"),
    margin=("order_contribution_margin", "sum")
).reset_index()

experiment["orders_per_customer"] = (
    experiment["orders"] / experiment["customers"]
)

experiment["margin_per_order"] = (
    experiment["margin"] / experiment["orders"]
)

fig = px.bar(
    experiment,
    x="experiment_group",
    y="orders_per_customer",
    color="experiment_group",
    title="Orders per Ordering Customer by Experiment Group",
    text_auto=".3f"
)

st.plotly_chart(fig, use_container_width=True)

st.dataframe(
    experiment.round(2),
    use_container_width=True,
    hide_index=True
)

st.info(
    "Note: This experiment panel uses customers who placed "
    "orders in the filtered dataset. For causal experiment "
    "comparisons, use the full assigned-customer population, "
    "including customers with zero orders, as in M4."
)

st.divider()

# ORDER EXPLORER

st.markdown("## 6. Order-Level Explorer")

search = st.text_input(
    "Search by Order ID or Customer ID"
)

explorer = filtered.copy()

if search:
    explorer = explorer[
        explorer["order_id"].astype(str).str.contains(
            search, case=False, na=False
        )
        | explorer["customer_id"].astype(str).str.contains(
            search, case=False, na=False
        )
    ]

display_columns = [
    "order_id",
    "customer_id",
    "city",
    "created_at_ist",
    "hour_band",
    "gmv",
    "discount",
    "refunded_gmv",
    "order_contribution_margin",
    "experiment_group"
]

st.dataframe(
    explorer[display_columns].sort_values(
        "created_at_ist", ascending=False
    ),
    use_container_width=True,
    hide_index=True
)

csv = explorer.to_csv(index=False).encode("utf-8")

st.download_button(
    "Download Filtered Orders CSV",
    data=csv,
    file_name="zippto_filtered_orders.csv",
    mime="text/csv"
)

st.success("Dashboard loaded successfully.")
