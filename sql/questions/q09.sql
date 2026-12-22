-- Question: What is the refund rate (refunded GMV as % of GMV) for night and for day orders since launch?
-- Assumption: A refund counts as night if its order was at night, even though it is stamped 6 hours later.
WITH sales AS (
    SELECT is_night, sum(gmv) AS gmv FROM orders WHERE since_launch GROUP BY is_night
), refunded AS (
    SELECT is_night, sum(refund_amount) AS refunds FROM refunds WHERE since_launch GROUP BY is_night
)
SELECT
    CASE WHEN is_night THEN 'night' ELSE 'day' END AS time_of_day,
    round(100.0 * refunds / gmv, 2) AS refund_rate_pct
FROM sales JOIN refunded USING (is_night)
ORDER BY is_night DESC;
