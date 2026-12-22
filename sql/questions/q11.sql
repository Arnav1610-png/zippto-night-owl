-- Question: How many raw rows have timestamps stamped in UTC?
-- Assumption: Counted before cleaning. A time ending in Z is UTC.
SELECT count(*) AS utc_rows
FROM raw_orders
WHERE created_at LIKE '%Z';
