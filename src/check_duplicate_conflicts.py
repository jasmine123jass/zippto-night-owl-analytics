
import pandas as pd

orders = pd.read_csv("data/raw/orders.csv")

# Columns that may legitimately differ between duplicate copies
ignore_columns = ["created_at", "source_system", "city"]

# Compare all remaining business fields
compare_columns = [
    col for col in orders.columns
    if col not in ignore_columns
]

# Find repeated order IDs
duplicate_orders = orders[
    orders["order_id"].duplicated(keep=False)
].copy()

conflicts = []

for order_id, group in duplicate_orders.groupby("order_id"):
    different_columns = []

    for col in compare_columns:
        if group[col].nunique(dropna=False) > 1:
            different_columns.append(col)

    if different_columns:
        conflicts.append({
            "order_id": order_id,
            "conflicting_columns": different_columns
        })

print("\n===== DUPLICATE CONFLICT AUDIT =====")
print("Repeated order IDs:", duplicate_orders["order_id"].nunique())
print("Groups with conflicting business fields:", len(conflicts))

if conflicts:
    print("\nExamples:")
    for item in conflicts[:20]:
        print(item)
else:
    print("No business-field conflicts found.")

print("\n===== SOURCE COMBINATIONS =====")
print(
    duplicate_orders.groupby("order_id")["source_system"]
    .agg(lambda x: " + ".join(sorted(set(x))))
    .value_counts()
)

print("\n===== AUDIT COMPLETED =====")
