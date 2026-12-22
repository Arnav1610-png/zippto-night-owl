-- Question: What is the average order value (GMV) of night orders and of day orders since launch?
-- Assumption: Before discounts and refunds, as the question asks for GMV.
SELECT
    CASE WHEN is_night THEN 'night' ELSE 'day' END AS time_of_day,
    round(avg(gmv), 2) AS average_order_value
FROM orders
WHERE since_launch
GROUP BY is_night
ORDER BY is_night DESC;
