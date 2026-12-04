-- Q: Does the uplift model rank customers well? (held-out test half only)
-- Decile 1 = customers the model expects to gain most from their best e-mail.
-- "Observed" uplift compares, inside each decile, customers who happened (at random) to get the
-- e-mail the model recommends with customers who got no e-mail. If the model works, observed
-- uplift should fall from decile 1 to decile 10.
WITH s AS (
    SELECT u.uplift_decile, u.predicted_visit_uplift, c.arm, c.buyer_type, u.best_email, c.visited, c.spend_usd
    FROM uplift_scores u JOIN customers c USING (customer_id)
)
SELECT uplift_decile,
       count(*)                                                        AS customers,
       round(100 * avg(predicted_visit_uplift), 3)                     AS predicted_visit_uplift_pp,
       round(100.0 * avg((best_email = 'mens_email')::INT), 1)         AS recommend_mens_pct,
       round(100.0 * avg((buyer_type = 'Both')::INT), 1)               AS bought_both_lines_pct,
       count(*) FILTER (WHERE arm = best_email)                        AS got_recommended_email,
       count(*) FILTER (WHERE arm = 'control')                         AS got_no_email,
       round(100 * (avg(visited) FILTER (WHERE arm = best_email)
                  - avg(visited) FILTER (WHERE arm = 'control')), 3)   AS observed_visit_uplift_pp,
       round(avg(spend_usd) FILTER (WHERE arm = best_email)
           - avg(spend_usd) FILTER (WHERE arm = 'control'), 4)         AS observed_spend_uplift_per_customer
FROM s
GROUP BY uplift_decile
ORDER BY uplift_decile;
