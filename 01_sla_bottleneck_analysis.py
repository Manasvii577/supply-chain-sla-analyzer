import sqlite3
import pandas as pd
import os

conn = sqlite3.connect("olist.db")

def find_csv(filename):
    for p in [filename, os.path.join("data", filename)]:
        if os.path.exists(p):
            return p
    raise FileNotFoundError(f"Could not find {filename}")

files = {
    "orders": find_csv("olist_orders_dataset.csv"),
    "items": find_csv("olist_order_items_dataset.csv"),
    "reviews": find_csv("olist_order_reviews_dataset.csv"),
    "sellers": find_csv("olist_sellers_dataset.csv"),
}

for table, path in files.items():
    df = pd.read_csv(path)
    df.to_sql(table, conn, if_exists="replace", index=False)
    print(f"Loaded {table}: {len(df):,} rows")

query_sla = """
WITH delivered_orders AS (
    SELECT 
        o.order_id,
        o.order_delivered_customer_date,
        o.order_estimated_delivery_date,
        CASE 
            WHEN julianday(o.order_delivered_customer_date) > julianday(o.order_estimated_delivery_date) THEN 1 
            ELSE 0 
        END AS is_late,
        ROUND(julianday(o.order_delivered_customer_date) - julianday(o.order_estimated_delivery_date), 1) AS delay_days,
        r.review_score
    FROM orders o
    LEFT JOIN reviews r ON o.order_id = r.order_id
    WHERE o.order_status = 'delivered' 
      AND o.order_delivered_customer_date IS NOT NULL
)
SELECT 
    is_late,
    COUNT(DISTINCT order_id) AS total_orders,
    ROUND(100.0 * COUNT(DISTINCT order_id) / SUM(COUNT(DISTINCT order_id)) OVER(), 2) AS pct_share,
    ROUND(AVG(review_score), 2) AS avg_review_score,
    ROUND(AVG(delay_days), 1) AS avg_days_vs_estimate
FROM delivered_orders
GROUP BY is_late;
"""

df_sla_summary = pd.read_sql_query(query_sla, conn)
print("\n--- SLA Performance & Customer Rating Impact ---")
print(df_sla_summary.to_string(index=False))