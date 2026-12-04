-- Q: Did the e-mail create MORE orders, or BIGGER orders? (buyers only)
SELECT arm,
       count(*)                                   AS buyers,
       round(avg(spend_usd), 2)                   AS avg_order_value,
       round(median(spend_usd), 2)                AS median_order_value,
       round(quantile_cont(spend_usd, 0.9), 2)    AS p90_order_value,
       round(max(spend_usd), 2)                   AS max_order_value,
       -- 499.00 is the largest value in the file; it looks like a cap applied by the data provider.
       sum((spend_usd >= 499)::INT)               AS orders_at_499
FROM customers
WHERE converted = 1
GROUP BY arm
ORDER BY CASE arm WHEN 'mens_email' THEN 1 WHEN 'womens_email' THEN 2 ELSE 3 END;
