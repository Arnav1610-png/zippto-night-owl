-- Question: What is the on-time % (delivered within the promised minutes) for night and for day orders since launch?
-- Assumption: Each order is judged by its own promise: 15 minutes at night, 10 by day. Nights are slower in actual minutes.
SELECT
    CASE WHEN is_night THEN 'night' ELSE 'day' END AS time_of_day,
    round(100.0 * avg((delivered_minutes <= promised_minutes)::INT), 2) AS on_time_pct,
    round(avg(delivered_minutes), 2) AS average_minutes
FROM orders
WHERE since_launch
GROUP BY is_night
ORDER BY is_night DESC;
