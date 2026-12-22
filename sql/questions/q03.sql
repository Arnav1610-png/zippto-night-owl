-- Question: What share of orders since launch are night orders (%)?
-- Assumption: Night is 00:00 up to, but not including, 04:00 Indian time.
SELECT
    round(100.0 * count(*) FILTER (WHERE is_night) / count(*), 2) AS night_share_pct,
    count(*) FILTER (WHERE is_night) AS night_orders,
    count(*) AS all_orders
FROM orders
WHERE since_launch;
