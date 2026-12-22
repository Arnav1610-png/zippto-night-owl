-- Question: How many duplicate order rows did you remove?
-- Assumption: The total counts every repeated row in orders.csv, including repeated refund rows. Order rows alone are shown too.
SELECT
    count(*) - count(DISTINCT order_id) AS duplicate_rows,
    count(*) FILTER (WHERE status <> 'REFUNDED')
        - count(DISTINCT order_id) FILTER (WHERE status <> 'REFUNDED') AS order_rows,
    count(*) FILTER (WHERE status = 'REFUNDED')
        - count(DISTINCT order_id) FILTER (WHERE status = 'REFUNDED') AS refund_rows
FROM raw_orders;
