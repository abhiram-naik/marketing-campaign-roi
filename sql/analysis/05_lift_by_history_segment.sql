-- Q: Do bigger past spenders respond more to the e-mail?
SELECT * EXCLUDE (dimension, segment_order)
FROM segment_lift
WHERE dimension = 'history_segment'
ORDER BY segment_order, arm;
