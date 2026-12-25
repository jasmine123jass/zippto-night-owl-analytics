
import pandas as pd
import json

# Load original dataset
orders = pd.read_csv("data/raw/orders.csv")
stores = pd.read_csv("data/raw/stores.csv")
rider_cost = pd.read_csv("data/raw/cost_rider_by_hour.csv")

print("\n========== 1. SOURCE SYSTEM ==========")
print(orders["source_system"].value_counts(dropna=False))

print("\n========== 2. ORDER STATUS ==========")
print(orders["status"].value_counts(dropna=False))

print("\n========== 3. STATUS VS TEST ORDERS ==========")
print(pd.crosstab(orders["status"], orders["is_test"]))

print("\n========== 4. CITY SPELLINGS ==========")
print(orders["city"].value_counts(dropna=False).sort_index())

print("\n========== 5. DUPLICATE ORDER IDS ==========")
print("Duplicate rows:", orders.duplicated().sum())
print("Repeated order IDs:", orders["order_id"].duplicated().sum())
print("Unique order IDs:", orders["order_id"].nunique())

duplicate_ids = orders[
    orders["order_id"].duplicated(keep=False)
]

print("\nDuplicate order examples:")
print(duplicate_ids.head(10).to_string(index=False))

print("\n========== 6. REFUND RECORDS ==========")
refunds = orders[orders["status"].str.upper() == "REFUNDED"]

print("Refund rows:", len(refunds))
print("Negative GMV rows:", (orders["gmv"] < 0).sum())
print("Refund GMV total:", refunds["gmv"].sum())

print("\nRefund examples:")
print(refunds.head(5).to_string(index=False))

print("\n========== 7. TIMESTAMP EXAMPLES ==========")
for system in orders["source_system"].dropna().unique():
    sample = orders.loc[
        orders["source_system"] == system, "created_at"
    ].head(5)

    print(f"\nSource: {system}")
    print(sample.to_list())

print("\n========== 8. MISSING DELIVERY MINUTES ==========")
print(
    orders.groupby("status")["delivered_minutes"]
    .agg(["count", "size"])
)

print("\n========== 9. STORE NIGHT SETTINGS ==========")
print(stores.groupby("city")["night_enabled"].agg(["count", "sum"]))

print("\n========== 10. RIDER COSTS ==========")
print(rider_cost.to_string(index=False))

print("\n========== 11. COST SHEET ==========")
with open("data/raw/cost_sheet.json") as f:
    print(json.dumps(json.load(f), indent=4))

print("\n========== INSPECTION COMPLETED ==========")
