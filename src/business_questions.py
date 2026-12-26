import pandas as pd
from pathlib import Path


# Load the original transactions and the prepared datasets
# required to answer the business questions.
raw = pd.read_csv("data/raw/orders.csv")
delivered_all = pd.read_csv("data/processed/delivered_orders.csv")
refunds = pd.read_csv("data/processed/refunds.csv")
economics = pd.read_csv("data/processed/order_economics.csv")
assignments = pd.read_csv("data/raw/experiment_assignment.csv")


# Convert timestamps to Indian Standard Time to ensure that
# orders are assigned to the correct business date and hour.
for df in [delivered_all, refunds, economics]:
    df["created_at_ist"] = pd.to_datetime(
        df["created_at_ist"], utc=True
    ).dt.tz_convert("Asia/Kolkata")


# Use the official launch date as the starting point for
# the post-launch business performance analysis.
launch = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")

delivered_all["since_launch"] = (
    delivered_all["created_at_ist"] >= launch
)

delivered = delivered_all[
    delivered_all["since_launch"]
].copy()

# Mark orders placed between midnight and 4 AM as night orders.
delivered["hour"] = delivered["created_at_ist"].dt.hour
delivered["is_night"] = delivered["hour"].between(0, 3)


# Refund transactions are stored separately from delivered orders.
# Link each refund to its original order to calculate the actual
# GMV retained by the business.
refunds["refund_amount"] = refunds["gmv"].abs()

refund_summary = (
    refunds.groupby("parent_order_id")["refund_amount"]
    .sum()
    .rename("refunded_gmv")
)

delivered = delivered.join(
    refund_summary,
    on="order_id"
)

# Orders without a refund record are treated as having no refund.
delivered["refunded_gmv"] = (
    delivered["refunded_gmv"].fillna(0)
)


# Q1. Check the total number of delivered orders across the
# complete dataset, covering all 16 weeks.
print("\nQ1. DELIVERED ORDERS ALL WEEKS")
print(len(delivered_all))


# Q2. Compare gross GMV with refunded GMV for each city
# to understand how much sales value was retained after refunds.
print("\nQ2. NET GMV BY CITY")

q2 = delivered.groupby("city").agg(
    gross_gmv=("gmv", "sum"),
    refunds=("refunded_gmv", "sum")
)

q2["net_gmv"] = q2["gross_gmv"] - q2["refunds"]

print(q2.sort_values("net_gmv", ascending=False).round(2))


# Q3. Measure the share of delivered orders placed during
# the defined late-night operating window.
print("\nQ3. NIGHT ORDER SHARE")

night_count = delivered["is_night"].sum()
total_count = len(delivered)

print("Night orders:", night_count)
print("Total orders:", total_count)
print("Night share %:", round(night_count / total_count * 100, 2))


# Q4. Compare average order value during night and daytime
# to understand differences in customer spending.
print("\nQ4. AOV NIGHT VS DAY")

print(
    delivered.groupby("is_night")
    .agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum")
    )
    .assign(
        aov=lambda x: x["gmv"] / x["orders"]
    )
    .round(2)
)


# Q5. Evaluate delivery reliability by checking whether
# completed deliveries met their promised delivery time.
print("\nQ5. ON-TIME DELIVERY %")

delivered["on_time"] = (
    delivered["delivered_minutes"]
    <= delivered["promised_minutes"]
)

print(
    delivered.groupby("is_night")["on_time"]
    .mean()
    .mul(100)
    .round(2)
)


# Q6. Use the prepared order economics dataset to compare
# total contribution margin and average margin per order
# between night and daytime operations.
print("\nQ6. CONTRIBUTION MARGIN NIGHT VS DAY")

economics["created_at_ist"] = pd.to_datetime(
    economics["created_at_ist"], utc=True
).dt.tz_convert("Asia/Kolkata")

economics["hour"] = economics["created_at_ist"].dt.hour
economics["is_night"] = economics["hour"].between(0, 3)

print(
    economics.groupby("is_night").agg(
        orders=("order_id", "count"),
        total_margin=("order_contribution_margin", "sum"),
        margin_per_order=("order_contribution_margin", "mean")
    ).round(2)
)


# Q7. Identify which city has the weakest average contribution
# margin during late-night hours.
print("\nQ7. WORST CITY FOR NIGHT MARGIN")

night_economics = economics[
    economics["is_night"]
]

q7 = night_economics.groupby("city").agg(
    orders=("order_id", "count"),
    total_margin=("order_contribution_margin", "sum"),
    margin_per_order=("order_contribution_margin", "mean")
).sort_values("margin_per_order")

print(q7.round(2))


# Q8. Measure how many customers placed multiple night orders.
# This helps assess whether late-night demand comes from
# returning customers or one-time purchases.
print("\nQ8. NIGHT REPEAT RATE")

night_customers = (
    delivered[delivered["is_night"]]
    .groupby("customer_id")["order_id"]
    .count()
)

repeat_rate = (
    (night_customers >= 2).sum()
    / len(night_customers) * 100
)

print("Night customers:", len(night_customers))
print("Repeat night customers:", (night_customers >= 2).sum())
print("Night repeat rate %:", round(repeat_rate, 2))


# Q9. Compare refunded GMV as a percentage of total GMV
# to understand whether refund levels differ between
# late-night and daytime orders.
print("\nQ9. REFUND RATE NIGHT VS DAY")

q9 = delivered.groupby("is_night").agg(
    gmv=("gmv", "sum"),
    refunded_gmv=("refunded_gmv", "sum")
)

q9["refund_rate_pct"] = (
    q9["refunded_gmv"] / q9["gmv"] * 100
)

print(q9.round(2))


# Q10. Review duplicate transaction records in the raw data.
# First identify exact duplicate rows, then check for additional
# repeated order IDs that may represent copied transactions.
print("\nQ10. DUPLICATE ROWS REMOVED")

print("Exact duplicates:", raw.duplicated().sum())

after_exact = raw.drop_duplicates()

print(
    "Additional repeated transaction copies:",
    after_exact["order_id"].duplicated().sum()
)

print(
    "Total duplicate copies removed:",
    len(raw) - len(after_exact.drop_duplicates(
        subset=["order_id"],
        keep="first"
    ))
)


# Q11. Count records originating from the legacy POS system.
# These records require timezone conversion because their
# original timestamps were stored in UTC.
print("\nQ11. RAW UTC TIMESTAMP ROWS")

print(
    "Legacy POS rows:",
    (raw["source_system"] == "legacy_pos").sum()
)


# Q12. Check the number of customers assigned to each
# experiment group before evaluating the free-delivery test.
print("\nQ12. EXPERIMENT GROUP ASSIGNMENT")

print(assignments["experiment_group"].value_counts())


print("\nBUSINESS QUESTIONS COMPLETED")