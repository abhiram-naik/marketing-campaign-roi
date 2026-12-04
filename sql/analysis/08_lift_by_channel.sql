-- Q: Does the lift differ by the channel the customer bought through last year?
SELECT * EXCLUDE (dimension, segment_order)
FROM segment_lift
WHERE dimension = 'channel'
ORDER BY segment_order, arm;
