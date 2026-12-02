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