
import pandas as pd
import numpy as np
from pathlib import Path
from scipy import stats

# 1. LOAD DATA

assignments = pd.read_csv("data/raw/experiment_assignment.csv")
customers = pd.read_csv("data/raw/customers.csv")
economics = pd.read_csv("data/processed/order_economics.csv")

economics["created_at_ist"] = pd.to_datetime(
    economics["created_at_ist"], utc=True
).dt.tz_convert("Asia/Kolkata")

launch = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")

# 2. FILTER NIGHT ORDERS SINCE LAUNCH

night = economics[
    (economics["created_at_ist"] >= launch)
    & (economics["created_at_ist"].dt.hour.between(0, 3))
].copy()

# 3. CREATE CUSTOMER-LEVEL EXPERIMENT DATA
# Include users with ZERO night orders

customer_data = assignments.merge(
    customers[["customer_id", "city"]],
    on="customer_id",
    how="left"
)

customer_orders = night.groupby("customer_id").agg(
    night_orders=("order_id", "count"),
    night_gmv=("gmv", "sum"),
    night_margin=("order_contribution_margin", "sum")
).reset_index()

customer_data = customer_data.merge(
    customer_orders,
    on="customer_id",
    how="left"
)

customer_data[["night_orders", "night_gmv", "night_margin"]] = (
    customer_data[["night_orders", "night_gmv", "night_margin"]]
    .fillna(0)
)

customer_data["converted"] = (
    customer_data["night_orders"] > 0
).astype(int)

# 4. EXPERIMENT SUMMARY

summary = customer_data.groupby("experiment_group").agg(
    assigned_users=("customer_id", "nunique"),
    converted_users=("converted", "sum"),
    total_night_orders=("night_orders", "sum"),
    total_gmv=("night_gmv", "sum"),
    total_margin=("night_margin", "sum"),
    avg_orders_per_user=("night_orders", "mean"),
    avg_gmv_per_user=("night_gmv", "mean"),
    avg_margin_per_user=("night_margin", "mean")
)

summary["conversion_pct"] = (
    summary["converted_users"] / summary["assigned_users"] * 100
)

summary["orders_per_converter"] = (
    summary["total_night_orders"] / summary["converted_users"]
)

summary["aov"] = (
    summary["total_gmv"] / summary["total_night_orders"]
)

print("\n========== EXPERIMENT GROUP SUMMARY ==========")
print(summary.round(3))

# 5. LIFT CALCULATION

treatment = summary.loc["free_delivery"]
control = summary.loc["control"]

order_lift = (
    treatment["avg_orders_per_user"]
    / control["avg_orders_per_user"] - 1
) * 100

conversion_lift = (
    treatment["conversion_pct"]
    / control["conversion_pct"] - 1
) * 100

print("\n========== EXPERIMENT LIFT ==========")
print(f"Night orders per assigned user lift: {order_lift:.2f}%")
print(f"Night conversion lift: {conversion_lift:.2f}%")

# 6. STATISTICAL SIGNIFICANCE: ORDER FREQUENCY
# Welch's independent two-sample t-test

free_users = customer_data.loc[
    customer_data["experiment_group"] == "free_delivery",
    "night_orders"
]

control_users = customer_data.loc[
    customer_data["experiment_group"] == "control",
    "night_orders"
]

test = stats.ttest_ind(
    free_users,
    control_users,
    equal_var=False
)

# Welch confidence interval for difference in means
difference = free_users.mean() - control_users.mean()

v1 = free_users.var(ddof=1) / len(free_users)
v2 = control_users.var(ddof=1) / len(control_users)

se = np.sqrt(v1 + v2)

df = (v1 + v2) ** 2 / (
    (v1 ** 2 / (len(free_users) - 1))
    + (v2 ** 2 / (len(control_users) - 1))
)

critical = stats.t.ppf(0.975, df)

ci_low = difference - critical * se
ci_high = difference + critical * se

print("\n========== ORDER FREQUENCY SIGNIFICANCE ==========")
print(f"Mean difference: {difference:.5f}")
print(f"95% CI: ({ci_low:.5f}, {ci_high:.5f})")
print(f"p-value: {test.pvalue:.6f}")

# 7. CONVERSION SIGNIFICANCE: TWO-PROPORTION Z TEST

n_t = int(treatment["assigned_users"])
n_c = int(control["assigned_users"])

x_t = int(treatment["converted_users"])
x_c = int(control["converted_users"])

p_t = x_t / n_t
p_c = x_c / n_c

pooled = (x_t + x_c) / (n_t + n_c)

se_conversion = np.sqrt(
    pooled * (1 - pooled) * (1/n_t + 1/n_c)
)

z_score = (p_t - p_c) / se_conversion
p_value_conversion = 2 * (1 - stats.norm.cdf(abs(z_score)))

print("\n========== CONVERSION SIGNIFICANCE ==========")
print(f"Free delivery conversion: {p_t*100:.3f}%")
print(f"Control conversion: {p_c*100:.3f}%")
print(f"Z-score: {z_score:.4f}")
print(f"p-value: {p_value_conversion:.6f}")

# 8. RANDOMISATION BALANCE CHECK: CITY

city_table = pd.crosstab(
    customer_data["city"],
    customer_data["experiment_group"]
)

chi2, city_p, dof, expected = stats.chi2_contingency(city_table)

print("\n========== CITY RANDOMISATION CHECK ==========")
print(city_table)
print(f"Chi-square p-value: {city_p:.6f}")

# 9. WEEKLY NOVELTY / TREND CHECK

night["week"] = (
    (night["created_at_ist"].dt.date - launch.date())
    .apply(lambda x: x.days // 7 + 1)
)

weekly_orders = (
    night.merge(
        assignments[["customer_id", "experiment_group"]],
        on="customer_id",
        how="inner"
    )
    .groupby(["week", "experiment_group"])
    .agg(night_orders=("order_id", "count"))
    .reset_index()
)

weekly_users = assignments.groupby(
    "experiment_group"
)["customer_id"].nunique()

weekly_orders["assigned_users"] = weekly_orders[
    "experiment_group"
].map(weekly_users)

weekly_orders["orders_per_user"] = (
    weekly_orders["night_orders"]
    / weekly_orders["assigned_users"]
)

print("\n========== WEEKLY EXPERIMENT TREND ==========")
print(weekly_orders.to_string(index=False))

# 10. SAVE OUTPUTS

Path("outputs").mkdir(exist_ok=True)

customer_data.to_csv(
    "outputs/experiment_customer_level.csv",
    index=False
)

summary.to_csv("outputs/experiment_summary.csv")

weekly_orders.to_csv(
    "outputs/experiment_weekly_trend.csv",
    index=False
)

print("\nM4 EXPERIMENT ANALYSIS COMPLETED")
