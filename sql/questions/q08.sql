-- Question: What is the night repeat rate: of customers with at least one night order since launch, what % placed 2 or more?
-- Assumption: Counts orders, so two orders on the same night count as a repeat.
WITH night_customers AS (
    SELECT customer_id, count(*) AS night_orders
    FROM orders
    WHERE since_launch AND is_night
    GROUP BY customer_id
)
SELECT
    round(100.0 * count(*) FILTER (WHERE night_orders >= 2) / count(*), 2) AS repeat_rate_pct,
    count(*) AS night_customers
FROM night_customers;
