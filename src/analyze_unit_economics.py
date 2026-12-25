
import pandas as pd
import json
from pathlib import Path

# 1. LOAD CLEANED DATA

orders = pd.read_csv("data/processed/delivered_orders.csv")
refunds = pd.read_csv("data/processed/refunds.csv")
stores = pd.read_csv("data/raw/stores.csv")
rider_costs = pd.read_csv("data/raw/cost_rider_by_hour.csv")

with open("data/raw/cost_sheet.json") as f:
    cost_sheet = json.load(f)

# Restore timezone-aware timestamps
orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"], utc=True
).dt.tz_convert("Asia/Kolkata")

orders["order_date"] = orders["created_at_ist"].dt.date
orders["hour"] = orders["created_at_ist"].dt.hour

# 2. KEEP ORDERS SINCE LAUNCH

launch_date = pd.Timestamp("2026-09-28").date()

orders = orders[
    orders["order_date"] >= launch_date
].copy()

# 3. LINK REFUNDS TO ORIGINAL ORDERS

refunds["refund_amount"] = refunds["gmv"].abs()

refund_summary = (
    refunds.groupby("parent_order_id")["refund_amount"]
    .sum()
    .reset_index()
    .rename(columns={
        "parent_order_id": "order_id",
        "refund_amount": "refunded_gmv"
    })
)

orders = orders.merge(
    refund_summary,
    on="order_id",
    how="left"
)

orders["refunded_gmv"] = orders["refunded_gmv"].fillna(0)


# 4. CALCULATE REVENUE AND ORDER COSTS

gross_margin = cost_sheet["gross_margin_on_goods"]
packaging_cost = cost_sheet["packaging_cost_per_order"]
night_store_cost = cost_sheet[
    "night_store_cost_per_store_per_night_inr"
]

orders["net_revenue"] = (
    gross_margin *
    (
        orders["gmv"]
        - orders["discount"]
        - orders["refunded_gmv"]
    )
    + orders["delivery_fee"]
)

orders = orders.merge(
    rider_costs,
    left_on="hour",
    right_on="hour",
    how="left"
)

if orders["rider_cost_per_order"].isna().any():
    raise ValueError("Missing rider cost for an order hour.")

orders["packaging_cost"] = packaging_cost


# 5. IDENTIFY NIGHT ORDERS

orders["is_night"] = orders["hour"].between(0, 3)


# 6. CALCULATE STORE-NIGHT COSTS


stores["night_enabled"] = (
    stores["night_enabled"].astype(str).str.lower()
    .map({"true": True, "false": False})
)

if stores["night_enabled"].isna().any():
    raise ValueError("Unexpected night_enabled values.")

night_stores = stores[
    stores["night_enabled"]
].copy()

# Generate every calendar night from launch
# through the final date in the dataset.
last_date = orders["order_date"].max()

all_nights = pd.date_range(
    start=launch_date,
    end=last_date,
    freq="D"
).date

store_nights = pd.MultiIndex.from_product(
    [night_stores["store_id"], all_nights],
    names=["store_id", "order_date"]
).to_frame(index=False)

# Count delivered night orders per store per night
night_orders = orders[
    orders["is_night"]
].groupby(
    ["store_id", "order_date"]
).size().reset_index(name="night_order_count")

store_nights = store_nights.merge(
    night_orders,
    on=["store_id", "order_date"],
    how="left"
)

store_nights["night_order_count"] = (
    store_nights["night_order_count"].fillna(0).astype(int)
)

store_nights["store_night_cost"] = night_store_cost

store_nights["allocated_cost_per_order"] = 0.0

active_mask = store_nights["night_order_count"] > 0

store_nights.loc[
    active_mask, "allocated_cost_per_order"
] = (
    night_store_cost /
    store_nights.loc[active_mask, "night_order_count"]
)

store_nights["unallocated_idle_cost"] = 0.0

store_nights.loc[
    ~active_mask, "unallocated_idle_cost"
] = night_store_cost

# 7. ATTACH STORE COST TO EACH NIGHT ORDER


allocation = store_nights[
    ["store_id", "order_date", "allocated_cost_per_order"]
]

orders = orders.merge(
    allocation,
    on=["store_id", "order_date"],
    how="left"
)

orders["allocated_cost_per_order"] = (
    orders["allocated_cost_per_order"].fillna(0)
)

orders["allocated_night_store_cost"] = (
    orders["allocated_cost_per_order"]
    .where(orders["is_night"], 0)
)

# 8. CALCULATE CONTRIBUTION MARGIN


orders["order_contribution_margin"] = (
    orders["net_revenue"]
    - orders["rider_cost_per_order"]
    - orders["packaging_cost"]
    - orders["allocated_night_store_cost"]
)

# 9. CREATE HOUR BANDS

orders["hour_band"] = pd.cut(
    orders["hour"],
    bins=[-1, 3, 7, 11, 15, 19, 23],
    labels=[
        "00:00-03:59 Night",
        "04:00-07:59",
        "08:00-11:59",
        "12:00-15:59",
        "16:00-19:59",
        "20:00-23:59"
    ]
)

# 10. CITY AND HOUR BAND ANALYSIS

analysis = orders.groupby(
    ["city", "hour_band"],
    observed=True
).agg(
    orders=("order_id", "count"),
    gmv=("gmv", "sum"),
    discounts=("discount", "sum"),
    refunds=("refunded_gmv", "sum"),
    net_revenue=("net_revenue", "sum"),
    rider_cost=("rider_cost_per_order", "sum"),
    packaging_cost=("packaging_cost", "sum"),
    allocated_store_cost=("allocated_night_store_cost", "sum"),
    allocated_margin=("order_contribution_margin", "sum")
).reset_index()

# Add idle store-night cost to the night band.
idle_cost = (
    store_nights.groupby("order_date")[
        "unallocated_idle_cost"
    ].sum().sum()
)

night_city_orders = orders[
    orders["is_night"]
].groupby("city").size()

# Attribute idle store costs to the relevant city.
store_city = night_stores[["store_id", "city"]]

idle_by_city = store_nights.merge(
    store_city,
    on="store_id",
    how="left"
)

idle_by_city = (
    idle_by_city.groupby("city")["unallocated_idle_cost"]
    .sum()
)

analysis["idle_store_cost"] = 0.0

for city, amount in idle_by_city.items():
    mask = (
        (analysis["city"] == city) &
        (analysis["hour_band"] == "00:00-03:59 Night")
    )
    analysis.loc[mask, "idle_store_cost"] = amount

analysis["fully_loaded_margin"] = (
    analysis["allocated_margin"] - analysis["idle_store_cost"]
)

analysis["allocated_margin_per_order"] = (
    analysis["allocated_margin"] / analysis["orders"]
)

analysis["fully_loaded_margin_per_order"] = (
    analysis["fully_loaded_margin"] / analysis["orders"]
)

# 11. STORE-NIGHT AUDIT

total_store_cost = store_nights["store_night_cost"].sum()
active_store_nights = int(active_mask.sum())
zero_order_store_nights = int((~active_mask).sum())

# 12. SAVE OUTPUTS

Path("outputs").mkdir(exist_ok=True)

orders.to_csv(
    "data/processed/order_economics.csv",
    index=False
)

analysis.to_csv(
    "outputs/city_hour_profitability.csv",
    index=False
)

store_nights.to_csv(
    "outputs/store_night_cost_audit.csv",
    index=False
)

# 13. PRINT RESULTS

print("\n========== ANALYSIS PERIOD ==========")
print("Launch date:", launch_date)
print("Last order date:", last_date)
print("Calendar nights:", len(all_nights))

print("\n========== NIGHT STORE COST AUDIT ==========")
print("Night-enabled stores:", len(night_stores))
print("Active store-nights:", active_store_nights)
print("Zero-order store-nights:", zero_order_store_nights)
print("Total night store cost: Rs.", round(total_store_cost, 2))
print("Idle store cost: Rs.", round(
    store_nights["unallocated_idle_cost"].sum(), 2
))

print("\n========== CITY / HOUR PROFITABILITY ==========")
print(analysis.round(2).to_string(index=False))

print("\n========== NIGHT VS DAY ==========")

night_day = orders.groupby("is_night").agg(
    orders=("order_id", "count"),
    revenue=("net_revenue", "sum"),
    allocated_margin=("order_contribution_margin", "sum"),
    avg_margin_per_order=("order_contribution_margin", "mean")
)

print(night_day.round(2))

print("\n========== COMPLETED ==========")
print("Saved: outputs/city_hour_profitability.csv")
print("Saved: outputs/store_night_cost_audit.csv")
print("Saved: data/processed/order_economics.csv")
