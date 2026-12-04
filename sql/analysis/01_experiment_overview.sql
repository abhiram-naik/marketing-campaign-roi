-- Q: What happened in each group in the two weeks after the e-mails went out?
SELECT arm,
       count(*)                                         AS customers,
       round(100.0 * count(*) / sum(count(*)) OVER (), 2) AS share_of_customers_pct,
       sum(visited)                                     AS visitors,
       round(100 * avg(visited), 3)                     AS visit_rate_pct,
       sum(converted)                                   AS buyers,
       round(100 * avg(converted), 3)                   AS conversion_rate_pct,
       round(sum(spend_usd), 2)                         AS revenue,
       round(avg(spend_usd), 4)                         AS spend_per_customer,
       round(sum(spend_usd) / nullif(sum(converted), 0), 2) AS avg_order_value,
       round(100.0 * sum(converted) / nullif(sum(visited), 0), 2) AS visit_to_purchase_pct
FROM customers
GROUP BY arm
ORDER BY CASE arm WHEN 'mens_email' THEN 1 WHEN 'womens_email' THEN 2 ELSE 3 END;
