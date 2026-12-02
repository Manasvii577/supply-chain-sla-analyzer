import sqlite3
import pandas as pd
import matplotlib.pyplot as plt

conn = sqlite3.connect("olist.db")

# 1. Stage-wise delivery durations (in days) for delivered orders with valid timestamps
stage_query = """
SELECT
    o.order_id,
    o.order_purchase_timestamp,
    o.order_approved_at,
    o.order_delivered_carrier_date,
    o.order_delivered_customer_date,
    o.order_estimated_delivery_date,
    CASE
        WHEN julianday(o.order_delivered_customer_date) > julianday(o.order_estimated_delivery_date)
        THEN 1 ELSE 0
    END AS is_late,
    (julianday(o.order_delivered_carrier_date) - julianday(o.order_approved_at)) AS seller_dispatch_days,
    (julianday(o.order_delivered_customer_date) - julianday(o.order_delivered_carrier_date)) AS carrier_transit_days,
    (julianday(o.order_delivered_customer_date) - julianday(o.order_approved_at)) AS total_fulfillment_days
FROM orders o
WHERE o.order_status = 'delivered'
  AND o.order_approved_at IS NOT NULL
  AND o.order_delivered_carrier_date IS NOT NULL
  AND o.order_delivered_customer_date IS NOT NULL
  AND o.order_estimated_delivery_date IS NOT NULL;
"""

stage_df = pd.read_sql_query(stage_query, conn)

valid_stages = stage_df[
    (stage_df["seller_dispatch_days"] >= 0)
    & (stage_df["carrier_transit_days"] >= 0)
    & (stage_df["total_fulfillment_days"] >= 0)
].copy()

summary_rows = []
for col in ["seller_dispatch_days", "carrier_transit_days", "total_fulfillment_days"]:
    s = valid_stages[col].dropna()
    summary_rows.append({
        "stage": col,
        "count": len(s),
        "mean_days": round(float(s.mean()), 2),
        "median_days": round(float(s.median()), 2),
        "p90_days": round(float(s.quantile(0.90)), 2),
        "max_days": round(float(s.max()), 2),
    })

print("\n--- Stage-Wise Delivery Duration Summary (Days) ---")
print(pd.DataFrame(summary_rows).to_string(index=False))

late_comp = (
    valid_stages.groupby("is_late")[["seller_dispatch_days", "carrier_transit_days", "total_fulfillment_days"]]
    .agg(["count", "mean", "median"])
)
print("\n--- Stage Durations: On-Time (0) vs. Late (1) ---")
print(late_comp.round(2))

# 2. Monthly SLA Breach Trend (by order purchase month)
trend_query = """
SELECT
    strftime('%Y-%m', o.order_purchase_timestamp) AS order_month,
    COUNT(*) AS delivered_orders,
    SUM(
        CASE
            WHEN julianday(o.order_delivered_customer_date) > julianday(o.order_estimated_delivery_date)
            THEN 1 ELSE 0
        END
    ) AS late_orders,
    ROUND(
        100.0 * SUM(
            CASE
                WHEN julianday(o.order_delivered_customer_date) > julianday(o.order_estimated_delivery_date)
                THEN 1 ELSE 0
            END
        ) / COUNT(*),
        2
    ) AS late_rate_pct
FROM orders o
WHERE o.order_status = 'delivered'
  AND o.order_purchase_timestamp IS NOT NULL
  AND o.order_delivered_customer_date IS NOT NULL
  AND o.order_estimated_delivery_date IS NOT NULL
GROUP BY order_month
HAVING delivered_orders >= 50
ORDER BY order_month;
"""

trend_df = pd.read_sql_query(trend_query, conn)
conn.close()

print("\n--- Monthly SLA Breach Trend (Months with >= 50 Delivered Orders) ---")
print(trend_df.to_string(index=False))

plt.figure(figsize=(10, 4.5))
plt.plot(trend_df["order_month"], trend_df["late_rate_pct"], marker="o", linewidth=2, color="#d63031")
plt.xticks(rotation=45, ha="right")
plt.title("Monthly SLA Late Delivery Rate Trend (%)")
plt.xlabel("Order Month (YYYY-MM)")
plt.ylabel("Late Delivery Rate (%)")
plt.grid(axis="y", linestyle="--", alpha=0.5)
plt.tight_layout()
plt.savefig("monthly_sla_trend.png", dpi=150)
print("\nSaved chart: monthly_sla_trend.png")