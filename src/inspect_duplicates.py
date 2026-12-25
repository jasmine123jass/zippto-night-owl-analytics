import pandas as pd

orders = pd.read_csv("data/raw/orders.csv")


duplicates = orders[
    orders["order_id"].duplicated(keep=False)
].copy()

print("\n===== DUPLICATE GROUP SIZE =====")

group_sizes = duplicates.groupby("order_id").size()
print(group_sizes.value_counts().sort_index())

print("\n===== STATUS COMBINATIONS =====")

status_combinations = (
    duplicates.groupby("order_id")["status"]
    .agg(lambda x: ", ".join(sorted(set(x))))
)

print(status_combinations.value_counts())

print("\n===== EXACT DUPLICATE CHECK =====")

exact_duplicates = orders.duplicated().sum()
print("Exact duplicate rows:", exact_duplicates)

after_exact = orders.drop_duplicates()

print(
    "Repeated order IDs after removing exact duplicates:",
    after_exact["order_id"].duplicated().sum()
)

print("\n===== EXAMPLES OF REMAINING DUPLICATE IDS =====")

remaining = after_exact[
    after_exact["order_id"].duplicated(keep=False)
]

for order_id in remaining["order_id"].drop_duplicates().head(5):
    print(f"\nOrder ID: {order_id}")
    print(
        remaining[remaining["order_id"] == order_id]
        .to_string(index=False)
    )

print("\n===== COMPLETED =====")