-- Q: Does the e-mail work better when it matches what the customer bought before?
SELECT * EXCLUDE (dimension, segment_order)
FROM segment_lift
WHERE dimension = 'buyer_type'
ORDER BY segment_order, arm;
