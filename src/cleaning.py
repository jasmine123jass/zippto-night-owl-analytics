import pandas as pd
from pathlib import Path


# Start with the original transaction file and record its size.
# This gives us a baseline for measuring how much data is removed
# during the cleaning process.
orders = pd.read_csv("data/raw/orders.csv")

raw_count = len(orders)

print("RAW ROWS:", raw_count)


# Remove exact copies of transaction rows before checking for
# repeated order IDs. This avoids counting identical records twice.
exact_duplicates = orders.duplicated().sum()

orders = orders.drop_duplicates().copy()

print("EXACT DUPLICATES REMOVED:", exact_duplicates)


# Some transactions appear in both the app and legacy POS systems.
# Keep one record per order, giving preference to the app version
# when the same transaction is available from both sources.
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


# City names are not always recorded consistently across systems.
# Standardise common abbreviations and spelling variations so
# that the same city is not split into multiple categories.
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

# Flag any city value that was not covered by the mapping.
# This prevents unexpected locations from entering the analysis.
if orders["city"].isna().any():
    raise ValueError("Unknown city names found. Check city mapping.")

print("\nSTANDARDIZED CITIES:")
print(orders["city"].value_counts())


# The two source systems use different timestamp conventions.
# Convert both into IST before calculating order dates and
# identifying late-night transactions.
orders["created_at_ist"] = pd.Series(
    pd.NaT,
    index=orders.index,
    dtype="datetime64[ns, Asia/Kolkata]"
)

legacy_mask = orders["source_system"] == "legacy_pos"
app_mask = orders["source_system"] == "app"

# Legacy POS timestamps are stored in UTC, so convert them
# to Indian Standard Time.
legacy_utc = pd.to_datetime(
    orders.loc[legacy_mask, "created_at"],
    utc=True,
    errors="coerce"
)

orders.loc[legacy_mask, "created_at_ist"] = (
    legacy_utc.dt.tz_convert("Asia/Kolkata")
)

# App timestamps already represent IST. Localise them without
# applying another timezone conversion.
app_ist = pd.to_datetime(
    orders.loc[app_mask, "created_at"],
    errors="coerce"
).dt.tz_localize("Asia/Kolkata")

orders.loc[app_mask, "created_at_ist"] = app_ist

# Every transaction needs a valid timestamp for the time-based
# analysis, so stop if any conversion was unsuccessful.
if orders["created_at_ist"].isna().any():
    raise ValueError("Some timestamps could not be converted.")

print("\nTIMESTAMP CONVERSION COMPLETED")


# Standardise transaction status values and create useful flags
# for identifying test orders, night orders and post-launch activity.
orders["status"] = orders["status"].str.upper().str.strip()

orders["is_test"] = orders["is_test"].astype(bool)

# The analysis defines the night period as midnight to 4 AM.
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

# Refund records use a separate transaction ID. Remove the refund
# suffix to identify the original order they belong to.
orders["parent_order_id"] = orders["order_id"].str.replace(
    r"-R$",
    "",
    regex=True
)


# Keep the complete cleaned transaction history, but create
# separate datasets for delivered orders and refund records.
# Test transactions are excluded from both business datasets.
delivered = orders[
    (orders["status"] == "DELIVERED") &
    (~orders["is_test"])
].copy()

refunds = orders[
    (orders["status"] == "REFUNDED") &
    (~orders["is_test"])
].copy()


# Create the output directories if they do not already exist.
# This makes the script easier to run on a fresh project setup.
Path("data/processed").mkdir(
    parents=True,
    exist_ok=True
)

Path("outputs").mkdir(
    parents=True,
    exist_ok=True
)

# Store the cleaned transaction history and the two separate
# datasets used by the profitability analysis.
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


# Summarise the cleaning results so that the original row count
# can be compared with the records remaining after each step.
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

# Keep a separate summary file for reporting and data-quality
# checks without needing to run the entire cleaning process again.
pd.Series(summary).to_csv(
    "outputs/cleaning_summary.csv",
    header=["value"]
)

print("\nCLEANING COMPLETED SUCCESSFULLY!")