-- Q: Were the three groups alike BEFORE the e-mails (so any difference after is caused by the e-mail)?
-- Pre-campaign attributes only. Standardised differences are in reports/tables/balance_check.csv.
SELECT arm,
       count(*)                                     AS customers,
       round(avg(recency_months), 3)                AS avg_recency_months,
       round(avg(history_usd), 2)                   AS avg_past_year_spend,
       round(100 * avg(bought_mens), 2)             AS bought_mens_pct,
       round(100 * avg(bought_womens), 2)           AS bought_womens_pct,
       round(100 * avg(is_new_customer), 2)         AS new_customer_pct,
       round(100 * avg((zip_area = 'Urban')::INT), 2)     AS urban_pct,
       round(100 * avg((zip_area = 'Suburban')::INT), 2)  AS suburban_pct,
       round(100 * avg((zip_area = 'Rural')::INT), 2)     AS rural_pct,
       round(100 * avg((channel = 'Web')::INT), 2)        AS web_pct,
       round(100 * avg((channel = 'Phone')::INT), 2)      AS phone_pct,
       round(100 * avg((channel = 'Multichannel')::INT), 2) AS multichannel_pct
FROM customers
GROUP BY arm
ORDER BY CASE arm WHEN 'mens_email' THEN 1 WHEN 'womens_email' THEN 2 ELSE 3 END;
