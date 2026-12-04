-- Q: Which e-mail does the model recommend for each kind of customer? (held-out test half)
SELECT c.buyer_type,
       count(*)                                                    AS customers,
       round(100.0 * avg((u.best_email = 'mens_email')::INT), 1)   AS recommend_mens_pct,
       round(100.0 * avg((u.best_email = 'womens_email')::INT), 1) AS recommend_womens_pct,
       round(100 * avg(u.predicted_visit_uplift), 3)               AS avg_predicted_visit_uplift_pp
FROM uplift_scores u JOIN customers c USING (customer_id)
GROUP BY c.buyer_type
ORDER BY CASE c.buyer_type WHEN 'Men''s only' THEN 1 WHEN 'Women''s only' THEN 2 ELSE 3 END;
