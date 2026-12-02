import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import os

conn = sqlite3.connect("olist.db")

# Load products & translation tables into SQLite
for table, fname in [
    ("products", "olist_products_dataset.csv"),
    ("cat_trans", "product_category_name_translation.csv"),
]:
    path = fname if os.path.exists(fname) else os.path.join("data", fname)
    pd.read_csv(path).to_sql(table, conn, if_exists="replace", index=False)

# 1. Root-Cause Split: Seller Dispatch Delay vs Carrier Transit Delay (among Late Orders)
query_root_cause = """
WITH late_orders_detail AS (
    SELECT DISTINCT
        o.order_id,
        CASE 
            WHEN julianday(o.order_delivered_carrier_date) > julianday(i.shipping_limit_date) THEN 1 
            ELSE 0 
        END AS seller_late_dispatch
    FROM orders o
    JOIN items i ON o.order_id = i.order_id
    WHERE o.order_status = 'delivered'
      AND o.order_delivered_customer_date IS NOT NULL
      AND o.order_delivered_carrier_date IS NOT NULL
      AND julianday(o.order_delivered_customer_date) > julianday(o.order_estimated_delivery_date)
)
SELECT 
    CASE 
        WHEN seller_late_dispatch = 1 THEN 'Seller Dispatch Delay'
        ELSE 'Carrier / Transit Delay'
    END AS delay_root_cause,
    COUNT(DISTINCT order_id) AS late_orders,
    ROUND(100.0 * COUNT(DISTINCT order_id) / SUM(COUNT(DISTINCT order_id)) OVER(), 2) AS pct_of_late_orders
FROM late_orders_detail
GROUP BY seller_late_dispatch
ORDER BY late_orders DESC;
"""

df_root = pd.read_sql_query(query_root_cause, conn)
print("\n--- Root Cause of Late Deliveries ---")
print(df_root.to_string(index=False))

# 2. Top 10 Worst Product Categories by Late Rate (Min 500 Orders)
query_categories = """
WITH cat_sla AS (
    SELECT DISTINCT
        o.order_id,
        COALESCE(ct.product_category_name_english, p.product_category_name, 'unknown') AS category,
        CASE 
            WHEN julianday(o.order_delivered_customer_date) > julianday(o.order_estimated_delivery_date) THEN 1 
            ELSE 0 
        END AS is_late
    FROM orders o
    JOIN items i ON o.order_id = i.order_id
    JOIN products p ON i.product_id = p.product_id
    LEFT JOIN cat_trans ct ON p.product_category_name = ct.product_category_name
    WHERE o.order_status = 'delivered'
      AND o.order_delivered_customer_date IS NOT NULL
)
SELECT 
    category,
    COUNT(DISTINCT order_id) AS total_orders,
    SUM(is_late) AS late_orders,
    ROUND(100.0 * SUM(is_late) / COUNT(DISTINCT order_id), 2) AS late_rate_pct
FROM cat_sla
GROUP BY category
HAVING COUNT(DISTINCT order_id) >= 500
ORDER BY late_rate_pct DESC
LIMIT 10;
"""

df_cat = pd.read_sql_query(query_categories, conn)
print("\n--- Top 10 Categories by Late Delivery Rate (Min 500 Orders) ---")
print(df_cat.to_string(index=False))

# Save 2-Panel Executive Visual
fig, axes = plt.subplots(1, 2, figsize=(13, 5))

axes[0].bar(df_root["delay_root_cause"], df_root["pct_of_late_orders"], color=["#e67e22", "#c0392b"], width=0.5)
axes[0].set_title("Root Cause Share of Late Deliveries (%)")
axes[0].set_ylabel("Share of Late Orders (%)")
axes[0].set_ylim(0, 100)
for idx, val in enumerate(df_root["pct_of_late_orders"]):
    axes[0].text(idx, val + 2, f"{val}%", ha="center", fontweight="bold")

top_cat = df_cat.head(8).iloc[::-1]
axes[1].barh(top_cat["category"], top_cat["late_rate_pct"], color="#2c3e50")
axes[1].set_title("Top 8 Categories by SLA Breach Rate (%)")
axes[1].set_xlabel("Late Delivery Rate (%)")

plt.tight_layout()
plt.savefig("sla_root_cause_analysis.png", dpi=150)
print("\nSaved chart: sla_root_cause_analysis.png")