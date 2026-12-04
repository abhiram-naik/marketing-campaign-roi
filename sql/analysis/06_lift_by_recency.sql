-- Q: Do recent buyers respond more than lapsing ones?
SELECT * EXCLUDE (dimension, segment_order)
FROM segment_lift
WHERE dimension = 'recency_band'
ORDER BY segment_order, arm;
