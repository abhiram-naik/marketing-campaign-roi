-- Q: Does the lift differ for urban, suburban and rural customers?
SELECT * EXCLUDE (dimension, segment_order)
FROM segment_lift
WHERE dimension = 'zip_area'
ORDER BY segment_order, arm;
