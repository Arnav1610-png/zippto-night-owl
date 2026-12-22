-- Question: How many delivered orders are there after cleaning (all 16 weeks)?
-- Assumption: Repeats, test orders and cancelled orders are removed. Refunded orders still count, because they were delivered.
SELECT count(*) AS delivered_orders
FROM orders;
