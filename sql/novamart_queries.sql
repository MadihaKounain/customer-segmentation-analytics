-- ============================================================
-- NovaMart Analytics — Production SQL Queries
-- Database: PostgreSQL | Schema: public
-- Run order: 01 → 06 (each query is independent)
-- ============================================================


-- ── Q1: Monthly Revenue & Order Volume Trend ─────────────────
-- Purpose: Track revenue health month-over-month
-- KPI: Revenue, AOV, MoM growth %
SELECT
    DATE_TRUNC('month', o.order_purchase_timestamp)::DATE  AS revenue_month,
    COUNT(DISTINCT o.order_id)                             AS total_orders,
    COUNT(DISTINCT o.customer_id)                          AS unique_customers,
    ROUND(SUM(oi.price)::NUMERIC, 2)                       AS gross_revenue,
    ROUND(SUM(oi.freight_value)::NUMERIC, 2)               AS freight_revenue,
    ROUND(SUM(oi.price + oi.freight_value)::NUMERIC, 2)    AS total_revenue,
    ROUND(AVG(oi.price + oi.freight_value)::NUMERIC, 2)    AS aov,
    ROUND(
        (SUM(oi.price) - LAG(SUM(oi.price)) OVER (ORDER BY DATE_TRUNC('month', o.order_purchase_timestamp)))
        / NULLIF(LAG(SUM(oi.price)) OVER (ORDER BY DATE_TRUNC('month', o.order_purchase_timestamp)), 0)
        * 100, 1
    )                                                       AS revenue_mom_pct
FROM olist_orders o
JOIN olist_order_items oi ON o.order_id = oi.order_id
WHERE o.order_status = 'delivered'
GROUP BY 1
ORDER BY 1;


-- ── Q2: Top 10 Customers by Lifetime Revenue ─────────────────
-- Purpose: Identify highest-value customers for VIP treatment
WITH customer_orders AS (
    SELECT
        c.customer_unique_id,
        c.customer_city,
        c.customer_state,
        COUNT(DISTINCT o.order_id)             AS total_orders,
        ROUND(SUM(oi.price)::NUMERIC, 2)       AS lifetime_revenue,
        MIN(o.order_purchase_timestamp)        AS first_purchase,
        MAX(o.order_purchase_timestamp)        AS last_purchase,
        ROUND(AVG(r.review_score)::NUMERIC, 2) AS avg_review
    FROM olist_customers c
    JOIN olist_orders o        ON c.customer_id  = o.customer_id
    JOIN olist_order_items oi  ON o.order_id     = oi.order_id
    LEFT JOIN olist_order_reviews r ON o.order_id = r.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY 1, 2, 3
)
SELECT
    customer_unique_id,
    customer_city,
    customer_state,
    total_orders,
    lifetime_revenue,
    ROUND(lifetime_revenue / total_orders, 2)                        AS avg_order_value,
    DATE_PART('day', last_purchase - first_purchase)::INT            AS customer_lifespan_days,
    first_purchase::DATE,
    last_purchase::DATE,
    avg_review
FROM customer_orders
ORDER BY lifetime_revenue DESC
LIMIT 10;


-- ── Q3: New vs. Repeat Customer Revenue Split ─────────────────
-- Purpose: Quantify retention problem; track repeat rate monthly
WITH customer_purchase_count AS (
    SELECT
        c.customer_unique_id,
        o.order_id,
        o.order_purchase_timestamp,
        oi.price,
        ROW_NUMBER() OVER (
            PARTITION BY c.customer_unique_id
            ORDER BY o.order_purchase_timestamp
        ) AS purchase_rank
    FROM olist_customers c
    JOIN olist_orders o        ON c.customer_id = o.customer_id
    JOIN olist_order_items oi  ON o.order_id    = oi.order_id
    WHERE o.order_status = 'delivered'
)
SELECT
    DATE_TRUNC('month', order_purchase_timestamp)::DATE              AS month,
    SUM(CASE WHEN purchase_rank = 1 THEN price ELSE 0 END)           AS new_customer_revenue,
    SUM(CASE WHEN purchase_rank > 1 THEN price ELSE 0 END)           AS repeat_customer_revenue,
    COUNT(DISTINCT CASE WHEN purchase_rank = 1 THEN customer_unique_id END)  AS new_customers,
    COUNT(DISTINCT CASE WHEN purchase_rank > 1 THEN customer_unique_id END)  AS repeat_customers,
    ROUND(
        COUNT(DISTINCT CASE WHEN purchase_rank > 1 THEN customer_unique_id END)::NUMERIC
        / NULLIF(COUNT(DISTINCT customer_unique_id), 0) * 100, 1
    )                                                                AS repeat_rate_pct
FROM customer_purchase_count
GROUP BY 1
ORDER BY 1;


-- ── Q4: Category Revenue, Volume & Freight Ratio ─────────────
-- Purpose: Identify high-margin vs low-margin categories
SELECT
    COALESCE(t.product_category_name_english, p.product_category_name) AS category,
    COUNT(DISTINCT oi.order_id)                       AS total_orders,
    COUNT(DISTINCT oi.product_id)                     AS unique_products,
    ROUND(SUM(oi.price)::NUMERIC, 2)                  AS gross_revenue,
    ROUND(AVG(oi.price)::NUMERIC, 2)                  AS avg_item_price,
    ROUND(AVG(oi.freight_value)::NUMERIC, 2)          AS avg_freight,
    ROUND(
        AVG(oi.freight_value) / NULLIF(AVG(oi.price), 0) * 100, 1
    )                                                 AS freight_to_price_pct,
    ROUND(AVG(r.review_score)::NUMERIC, 2)            AS avg_review_score
FROM olist_order_items oi
JOIN olist_orders o    ON oi.order_id   = o.order_id
JOIN olist_products p  ON oi.product_id = p.product_id
LEFT JOIN product_category_name_translation t
    ON p.product_category_name = t.product_category_name
LEFT JOIN olist_order_reviews r ON o.order_id = r.order_id
WHERE o.order_status = 'delivered'
GROUP BY 1
HAVING COUNT(DISTINCT oi.order_id) >= 100
ORDER BY gross_revenue DESC;


-- ── Q5: Customer Lifetime Value by Cohort (12-month) ─────────
-- Purpose: Measure how much each acquisition cohort is worth
WITH customer_metrics AS (
    SELECT
        c.customer_unique_id,
        DATE_TRUNC('month', MIN(o.order_purchase_timestamp))::DATE AS cohort_month,
        COUNT(DISTINCT o.order_id)                                  AS orders_12m,
        SUM(oi.price)                                               AS ltv_12m
    FROM olist_customers c
    JOIN olist_orders o        ON c.customer_id = o.customer_id
    JOIN olist_order_items oi  ON o.order_id    = oi.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY 1
)
SELECT
    cohort_month,
    COUNT(customer_unique_id)                                         AS cohort_size,
    ROUND(AVG(ltv_12m)::NUMERIC, 2)                                   AS avg_ltv,
    ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY ltv_12m)::NUMERIC, 2)
                                                                      AS median_ltv,
    ROUND(MAX(ltv_12m)::NUMERIC, 2)                                   AS max_ltv,
    ROUND(AVG(orders_12m)::NUMERIC, 2)                                AS avg_orders,
    ROUND(AVG(ltv_12m) / NULLIF(AVG(orders_12m), 0), 2)              AS implied_aov
FROM customer_metrics
GROUP BY 1
ORDER BY 1;


-- ── Q6: Seller Performance & Quality Scorecard ───────────────
-- Purpose: Flag underperforming sellers causing churn via late/bad delivery
SELECT
    oi.seller_id,
    COUNT(DISTINCT oi.order_id)                                        AS orders_fulfilled,
    ROUND(SUM(oi.price)::NUMERIC, 2)                                   AS gmv,
    ROUND(AVG(oi.price)::NUMERIC, 2)                                   AS avg_item_price,
    ROUND(AVG(r.review_score)::NUMERIC, 2)                             AS avg_review,
    COUNT(CASE WHEN r.review_score <= 2 THEN 1 END)                    AS low_reviews,
    ROUND(
        COUNT(CASE WHEN r.review_score <= 2 THEN 1 END)::NUMERIC
        / NULLIF(COUNT(DISTINCT oi.order_id), 0) * 100, 1
    )                                                                  AS bad_review_pct,
    ROUND(AVG(
        EXTRACT(EPOCH FROM
            (o.order_delivered_customer_date - o.order_purchase_timestamp))
        / 86400
    )::NUMERIC, 1)                                                     AS avg_delivery_days,
    COUNT(CASE WHEN o.order_delivered_customer_date
                    > o.order_estimated_delivery_date THEN 1 END)      AS late_orders,
    ROUND(
        COUNT(CASE WHEN o.order_delivered_customer_date
                       > o.order_estimated_delivery_date THEN 1 END)::NUMERIC
        / NULLIF(COUNT(DISTINCT oi.order_id), 0) * 100, 1
    )                                                                  AS late_delivery_pct
FROM olist_order_items oi
JOIN olist_orders o ON oi.order_id = o.order_id
LEFT JOIN olist_order_reviews r ON o.order_id = r.order_id
WHERE o.order_status = 'delivered'
GROUP BY 1
HAVING COUNT(DISTINCT oi.order_id) >= 50
ORDER BY bad_review_pct DESC
LIMIT 20;


-- ── Q7: State-Level Revenue & Customer Density ───────────────
-- Purpose: Identify saturated vs. untapped geographic markets
SELECT
    c.customer_state,
    COUNT(DISTINCT c.customer_unique_id)        AS unique_customers,
    COUNT(DISTINCT o.order_id)                  AS total_orders,
    ROUND(SUM(oi.price)::NUMERIC, 2)            AS gross_revenue,
    ROUND(AVG(oi.price)::NUMERIC, 2)            AS avg_order_value,
    ROUND(SUM(oi.price) /
          NULLIF(COUNT(DISTINCT c.customer_unique_id), 0), 2)  AS revenue_per_customer,
    ROUND(COUNT(DISTINCT o.order_id) /
          NULLIF(COUNT(DISTINCT c.customer_unique_id), 0)::NUMERIC, 2) AS orders_per_customer
FROM olist_customers c
JOIN olist_orders o        ON c.customer_id = o.customer_id
JOIN olist_order_items oi  ON o.order_id    = oi.order_id
WHERE o.order_status = 'delivered'
GROUP BY 1
ORDER BY gross_revenue DESC;
