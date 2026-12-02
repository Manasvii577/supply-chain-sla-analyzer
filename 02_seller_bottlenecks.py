import sqlite3
import pandas as pd
import matplotlib.pyplot as plt

conn = sqlite3.connect("olist.db")

query_sellers = """
WITH order_seller_sla AS (
    SELECT DISTINCT
        o.order_id,
        s.seller_state,
        CASE 
            WHEN julianday(o.order_delivered_customer_date) > julianday(o.order_estimated_delivery_date) THEN 1 
            ELSE 0 
        END AS is_late,
        julianday(o.order_delivered_customer_date) - julianday(o.order_estimated_delivery_date) AS delay_days,
        r.review_score
    FROM orders o
    JOIN items i ON o.order_id = i.order_id
    JOIN sellers s ON i.seller_id = s.seller_id
    LEFT JOIN reviews r ON o.order_id = r.order_id
    WHERE o.order_status = 'delivered'
      AND o.order_delivered_customer_date IS NOT NULL
)
SELECT 
    seller_state,
    COUNT(DISTINCT order_id) AS delivered_orders,
    SUM(is_late) AS late_orders,
    ROUND(100.0 * SUM(is_late) / COUNT(DISTINCT order_id), 2) AS late_rate_pct,
    ROUND(AVG(CASE WHEN is_late = 1 THEN delay_days END), 1) AS avg_late_days,
    ROUND(AVG(review_score), 2) AS avg_review
FROM order_seller_sla
GROUP BY seller_state
HAVING COUNT(DISTINCT order_id) >= 200
ORDER BY late_rate_pct DESC;
"""

df_state = pd.read_sql_query(query_sellers, conn)
print("\n--- Seller State SLA Bottlenecks (Min 200 Delivered Orders) ---")
print(df_state.to_string(index=False))

top10 = df_state.head(10).iloc[::-1]
plt.figure(figsize=(9, 5))
plt.barh(top10["seller_state"], top10["late_rate_pct"], color="#d9534f")
plt.xlabel("Late Delivery Rate (%)")
plt.ylabel("Seller State")
plt.title("Top 10 Seller States by SLA Breach Rate (Min 200 Orders)")
plt.tight_layout()
plt.savefig("sla_bottlenecks.png", dpi=150)
print("\nSaved chart: sla_bottlenecks.png")