-- 1. Overall SLA Breach Rate & Customer Review Impact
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

-- 2. Seller State Bottleneck Analysis (Min 200 Delivered Orders)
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
-- 5. Stage-Wise Delivery Duration Breakdown (On-Time vs. Late)
SELECT
    CASE
        WHEN julianday(o.order_delivered_customer_date) > julianday(o.order_estimated_delivery_date)
        THEN 'Late' ELSE 'On-Time'
    END AS delivery_status,
    COUNT(*) AS orders_count,
    ROUND(AVG(julianday(o.order_delivered_carrier_date) - julianday(o.order_approved_at)), 2) AS avg_seller_dispatch_days,
    ROUND(AVG(julianday(o.order_delivered_customer_date) - julianday(o.order_delivered_carrier_date)), 2) AS avg_carrier_transit_days,
    ROUND(AVG(julianday(o.order_delivered_customer_date) - julianday(o.order_approved_at)), 2) AS avg_total_fulfillment_days
FROM orders o
WHERE o.order_status = 'delivered'
  AND o.order_approved_at IS NOT NULL
  AND o.order_delivered_carrier_date IS NOT NULL
  AND o.order_delivered_customer_date IS NOT NULL
  AND o.order_estimated_delivery_date IS NOT NULL
  AND (julianday(o.order_delivered_carrier_date) - julianday(o.order_approved_at)) >= 0
  AND (julianday(o.order_delivered_customer_date) - julianday(o.order_delivered_carrier_date)) >= 0
GROUP BY delivery_status;

-- 6. Monthly SLA Breach Trend (Months with >= 50 Delivered Orders)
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
-- 7. Window Function: Top 3 Most Delayed Product Categories per Seller State
WITH state_cat_delays AS (
    SELECT
        s.seller_state,
        COALESCE(ct.product_category_name_english, p.product_category_name, 'unknown') AS category_name,
        COUNT(DISTINCT o.order_id) AS late_orders,
        ROUND(AVG(julianday(o.order_delivered_customer_date) - julianday(o.order_estimated_delivery_date)), 2) AS avg_days_late
    FROM orders o
    JOIN items i ON o.order_id = i.order_id
    JOIN sellers s ON i.seller_id = s.seller_id
    LEFT JOIN products p ON i.product_id = p.product_id
    LEFT JOIN cat_trans ct ON p.product_category_name = ct.product_category_name
    WHERE o.order_status = 'delivered'
      AND o.order_delivered_customer_date IS NOT NULL
      AND o.order_estimated_delivery_date IS NOT NULL
      AND julianday(o.order_delivered_customer_date) > julianday(o.order_estimated_delivery_date)
    GROUP BY s.seller_state, category_name
),
ranked_categories AS (
    SELECT
        seller_state,
        category_name,
        late_orders,
        avg_days_late,
        DENSE_RANK() OVER (PARTITION BY seller_state ORDER BY late_orders DESC) AS state_delay_rank
    FROM state_cat_delays
)
SELECT
    seller_state,
    state_delay_rank,
    category_name,
    late_orders,
    avg_days_late
FROM ranked_categories
WHERE state_delay_rank <= 3
ORDER BY seller_state, state_delay_rank;