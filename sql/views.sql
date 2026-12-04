-- Shared views used by the analysis queries.
--
-- customer_segments: one row per customer per "dimension" (buyer type, past spend, recency, ...),
-- so a single lift calculation (segment_lift) works for every way of slicing the customers.
CREATE OR REPLACE VIEW customer_segments AS
SELECT customer_id, arm, visited, converted, spend_usd,
       'all' AS dimension, 'All customers' AS segment, 1 AS segment_order
FROM customers
UNION ALL
SELECT customer_id, arm, visited, converted, spend_usd,
       'buyer_type', buyer_type,
       CASE buyer_type WHEN 'Men''s only' THEN 1 WHEN 'Women''s only' THEN 2 WHEN 'Both' THEN 3 ELSE 4 END
FROM customers
UNION ALL
SELECT customer_id, arm, visited, converted, spend_usd,
       'history_segment', history_segment, history_segment_order
FROM customers
UNION ALL
SELECT customer_id, arm, visited, converted, spend_usd,
       'recency_band', recency_band, CAST(left(recency_band, 2) AS INTEGER)
FROM customers
UNION ALL
SELECT customer_id, arm, visited, converted, spend_usd,
       'zip_area', zip_area, CASE zip_area WHEN 'Urban' THEN 1 WHEN 'Suburban' THEN 2 ELSE 3 END
FROM customers
UNION ALL
SELECT customer_id, arm, visited, converted, spend_usd,
       'channel', channel, CASE channel WHEN 'Web' THEN 1 WHEN 'Phone' THEN 2 ELSE 3 END
FROM customers
UNION ALL
SELECT customer_id, arm, visited, converted, spend_usd,
       'customer_tenure',
       CASE WHEN is_new_customer = 1 THEN 'New (first purchase in last 12 months)' ELSE 'Existing' END,
       CASE WHEN is_new_customer = 1 THEN 1 ELSE 2 END
FROM customers;

-- Outcome rates for every (dimension, segment, arm).
CREATE OR REPLACE VIEW arm_stats AS
SELECT dimension, segment, segment_order, arm,
       count(*)              AS customers,
       avg(visited)          AS visit_rate,
       avg(converted)        AS conversion_rate,
       avg(spend_usd)        AS spend_per_customer,
       var_samp(spend_usd)   AS spend_variance,
       sum(spend_usd)        AS revenue
FROM customer_segments
GROUP BY ALL;

-- Lift of each e-mail over the no-e-mail control group inside the same segment.
-- Because customers were assigned at random, treated-minus-control is the causal effect.
-- *_ci95 columns are the +/- half-width of a 95% confidence interval (normal approximation,
-- fine at these sample sizes). Small segments have wide intervals: read them before the point estimate.
CREATE OR REPLACE VIEW segment_lift AS
SELECT t.dimension, t.segment, t.segment_order, t.arm,
       t.customers,
       c.customers                                                          AS control_customers,
       round(100 * t.visit_rate, 3)                                         AS visit_rate_pct,
       round(100 * c.visit_rate, 3)                                         AS control_visit_rate_pct,
       round(100 * (t.visit_rate - c.visit_rate), 3)                        AS visit_lift_pp,
       round(100 * 1.96 * sqrt(t.visit_rate * (1 - t.visit_rate) / t.customers
                              + c.visit_rate * (1 - c.visit_rate) / c.customers), 3) AS visit_lift_ci95_pp,
       round(100 * t.conversion_rate, 3)                                    AS conversion_rate_pct,
       round(100 * c.conversion_rate, 3)                                    AS control_conversion_rate_pct,
       round(100 * (t.conversion_rate - c.conversion_rate), 3)              AS conversion_lift_pp,
       round(100 * 1.96 * sqrt(t.conversion_rate * (1 - t.conversion_rate) / t.customers
                              + c.conversion_rate * (1 - c.conversion_rate) / c.customers), 3) AS conversion_lift_ci95_pp,
       round(t.spend_per_customer, 4)                                       AS spend_per_customer,
       round(c.spend_per_customer, 4)                                       AS control_spend_per_customer,
       round(t.spend_per_customer - c.spend_per_customer, 4)                AS incremental_spend_per_customer,
       round(1.96 * sqrt(t.spend_variance / t.customers + c.spend_variance / c.customers), 4)
                                                                            AS incremental_spend_ci95,
       round((t.spend_per_customer - c.spend_per_customer) * t.customers, 2) AS incremental_revenue
FROM arm_stats t
JOIN arm_stats c
  ON c.dimension = t.dimension AND c.segment = t.segment AND c.arm = 'control'
WHERE t.arm <> 'control';
