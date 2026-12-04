-- Q: Do new customers respond differently from existing ones?
SELECT * EXCLUDE (dimension, segment_order)
FROM segment_lift
WHERE dimension = 'customer_tenure'
ORDER BY segment_order, arm;
