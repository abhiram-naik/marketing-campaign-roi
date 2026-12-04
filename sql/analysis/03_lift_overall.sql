-- Q: How much did each e-mail lift visits, purchases and spend versus no e-mail?
SELECT * EXCLUDE (dimension, segment_order)
FROM segment_lift
WHERE dimension = 'all'
ORDER BY segment_order, arm;
