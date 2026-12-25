
import pandas as pd
from pathlib import Path


# 1. LOAD RAW DATA


orders = pd.read_csv("data/raw/orders.csv")

raw_count = len(orders)

print("RAW ROWS:", raw_count)

# 2. REMOVE EXACT DUPLICATE ROWS


exact_duplicates = orders.duplicated().sum()

orders = orders.drop_duplicates().copy()

print("EXACT DUPLICATES REMOVED:", exact_duplicates)


# 3. SELECT ONE RECORD PER TRANSACTION


# Prefer app when the same transaction exists
# in both app and legacy_pos.

orders["source_priority"] = orders["source_system"].map({
    "app": 0,
    "legacy_pos": 1
}).fillna(2)

orders = orders.sort_values(
    ["order_id", "source_priority"]
)

repeated_ids = orders["order_id"].duplicated().sum()

orders = orders.drop_duplicates(
    subset=["order_id"],
    keep="first"
).copy()

print("REPEATED TRANSACTION ROWS REMOVED:", repeated_ids)

orders = orders.drop(columns=["source_priority"])


# 4. STANDARDIZE CITY NAMES


city_mapping = {
    "blr": "Bengaluru",
    "bangalore": "Bengaluru",
    "bengaluru": "Bengaluru",
    "bombay": "Mumbai",
    "mumbai": "Mumbai",
    "gurgaon": "Gurugram",
    "gurugram": "Gurugram",
    "hyd": "Hyderabad",
    "hyderabad": "Hyderabad"
}

orders["city"] = (
    orders["city"]
    .astype(str)
    .str.strip()
    .str.lower()
    .map(city_mapping)
)

if orders["city"].isna().any():
    raise ValueError("Unknown city names found. Check city mapping.")

print("\nSTANDARDIZED CITIES:")
print(orders["city"].value_counts())



# 5. CONVERT TIMESTAMPS TO IST


# Convert both sources into timezone-aware IST timestamps.

orders["created_at_ist"] = pd.Series(
    pd.NaT,
    index=orders.index,
    dtype="datetime64[ns, Asia/Kolkata]"
)

legacy_mask = orders["source_system"] == "legacy_pos"
app_mask = orders["source_system"] == "app"

# Legacy POS timestamps are UTC
legacy_utc = pd.to_datetime(
    orders.loc[legacy_mask, "created_at"],
    utc=True,
    errors="coerce"
)

orders.loc[legacy_mask, "created_at_ist"] = (
    legacy_utc.dt.tz_convert("Asia/Kolkata")
)

# App timestamps are already IST
app_ist = pd.to_datetime(
    orders.loc[app_mask, "created_at"],
    errors="coerce"
).dt.tz_localize("Asia/Kolkata")

orders.loc[app_mask, "created_at_ist"] = app_ist

if orders["created_at_ist"].isna().any():
    raise ValueError("Some timestamps could not be converted.")

print("\nTIMESTAMP CONVERSION COMPLETED")


# 6. CREATE ANALYSIS FLAGS


orders["status"] = orders["status"].str.upper().str.strip()

orders["is_test"] = orders["is_test"].astype(bool)

orders["is_night"] = (
    orders["created_at_ist"].dt.hour.isin([0, 1, 2, 3])
)

orders["order_date_ist"] = (
    orders["created_at_ist"].dt.date
)

launch_date = pd.Timestamp(
    "2026-09-28",
    tz="Asia/Kolkata"
)

orders["since_launch"] = (
    orders["created_at_ist"] >= launch_date
)

# Link refund transactions to original order IDs
orders["parent_order_id"] = orders["order_id"].str.replace(
    r"-R$",
    "",
    regex=True
)


# 7. SEPARATE BUSINESS DATA


# Keep all cleaned records in the main file.
# Use delivered, non-test records for order analysis.

delivered = orders[
    (orders["status"] == "DELIVERED") &
    (~orders["is_test"])
].copy()

refunds = orders[
    (orders["status"] == "REFUNDED") &
    (~orders["is_test"])
].copy()


# 8. SAVE CLEANED DATASETS


Path("data/processed").mkdir(
    parents=True,
    exist_ok=True
)

Path("outputs").mkdir(
    parents=True,
    exist_ok=True
)

orders.to_csv(
    "data/processed/cleaned_transactions.csv",
    index=False
)

delivered.to_csv(
    "data/processed/delivered_orders.csv",
    index=False
)

refunds.to_csv(
    "data/processed/refunds.csv",
    index=False
)


# 9. CLEANING SUMMARY


summary = {
    "raw_rows": raw_count,
    "exact_duplicates_removed": int(exact_duplicates),
    "repeated_transaction_rows_removed": int(repeated_ids),
    "cleaned_transaction_rows": len(orders),
    "delivered_non_test_orders": len(delivered),
    "refund_transactions": len(refunds),
    "test_transactions": int(orders["is_test"].sum()),
    "remaining_duplicate_ids": int(orders["order_id"].duplicated().sum()),
    "missing_timestamps": int(orders["created_at_ist"].isna().sum())
}

print("\n========== CLEANING SUMMARY ==========")

for key, value in summary.items():
    print(f"{key}: {value}")

pd.Series(summary).to_csv(
    "outputs/cleaning_summary.csv",
    header=["value"]
)

print("\nCLEANING COMPLETED SUCCESSFULLY!")
