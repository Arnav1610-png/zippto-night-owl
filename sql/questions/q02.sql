-- Question: What is the net GMV (GMV minus refunds) by city since launch? Rank the cities.
-- Assumption: A refund belongs to its order's date and city, not the date it was paid back.
WITH sales AS (
    SELECT city, sum(gmv) AS gmv FROM orders WHERE since_launch GROUP BY city
), refunded AS (
    SELECT city, sum(refund_amount) AS refunds FROM refunds WHERE since_launch GROUP BY city
)
SELECT
    rank() OVER (ORDER BY gmv - refunds DESC) AS rank,
    city,
    gmv - refunds AS net_gmv
FROM sales JOIN refunded USING (city)
ORDER BY rank;
