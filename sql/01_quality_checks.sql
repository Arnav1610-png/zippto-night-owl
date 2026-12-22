-- One row per data problem: how many rows it touches, and the answer you would
-- publish by ignoring it next to the right one. analysis/clean.py turns this
-- into docs/data_quality.md.

WITH
-- Orders labelled as if every time were already Indian time.
times_ignored AS (
    SELECT hour(t) < 4 AS is_night, t >= TIMESTAMP '2026-09-28' AS since_launch
    FROM (
        SELECT CASE WHEN source_system = 'legacy_pos'
                    THEN placed_at - INTERVAL 330 MINUTE ELSE placed_at END AS t
        FROM orders
    )
),
sales AS (SELECT sum(gmv) AS gmv FROM orders WHERE since_launch),
night_sales AS (SELECT sum(gmv) AS gmv FROM orders WHERE since_launch AND is_night),
real_rows AS (SELECT * FROM orders_unique WHERE NOT is_test)

SELECT 1 AS n, 'Two time zones in one column' AS issue,
    'Times ending in Z are UTC; they all come from legacy_pos' AS how_found,
    (SELECT count(*) FROM raw_orders WHERE created_at LIKE '%Z') AS rows_affected,
    'Add 5h30m to the UTC rows' AS fix,
    'Night share of orders since launch, %' AS answer,
    (SELECT 100.0 * avg(is_night::INT) FROM times_ignored WHERE since_launch) AS wrong_answer,
    (SELECT 100.0 * avg(is_night::INT) FROM orders WHERE since_launch) AS right_answer

UNION ALL SELECT 2, '13 spellings of 4 cities',
    'Listed every distinct value; checked against the store''s city',
    (SELECT count(*) FROM raw_orders
     WHERE city NOT IN ('Bengaluru', 'Mumbai', 'Gurugram', 'Hyderabad')),
    'Map each spelling to one of 4 names',
    'Bengaluru GMV since launch, Rs (only rows spelled "Bengaluru")',
    (SELECT sum(o.gmv) FROM orders o
     JOIN (SELECT order_id, min(city) AS spelling FROM raw_orders GROUP BY order_id) r
       USING (order_id)
     WHERE o.since_launch AND r.spelling = 'Bengaluru'),
    (SELECT sum(gmv) FROM orders WHERE since_launch AND city = 'Bengaluru')

UNION ALL SELECT 3, 'Repeated orders',
    'More than one row with the same order_id',
    (SELECT count(*) - count(DISTINCT order_id) FROM raw_orders),
    'Keep one row per order_id',
    'Delivered orders, all 16 weeks',
    (SELECT count(*) FROM orders_fixed WHERE status = 'DELIVERED' AND NOT is_test),
    (SELECT count(*) FROM orders)

UNION ALL SELECT 4, 'Test orders',
    'is_test is True; all are Rs 1 from customer C_TEST_QA',
    (SELECT count(*) FROM orders_unique WHERE is_test),
    'Remove',
    'Average order value, all 16 weeks, Rs',
    (SELECT avg(gmv) FROM orders_unique WHERE status = 'DELIVERED'),
    (SELECT avg(gmv) FROM orders)

UNION ALL SELECT 5, 'Cancelled orders carry a sales value',
    'status is CANCELLED but gmv is not zero',
    (SELECT count(*) FROM real_rows WHERE status = 'CANCELLED'),
    'Leave out of delivered orders',
    'GMV, all 16 weeks, Rs',
    (SELECT sum(gmv) FROM real_rows WHERE status IN ('DELIVERED', 'CANCELLED')),
    (SELECT sum(gmv) FROM orders)

UNION ALL SELECT 6, 'Refund IDs do not match order IDs',
    'Joining on order_id matches no refunds, because refund IDs end in -R',
    (SELECT count(*) FROM real_rows WHERE status = 'REFUNDED'),
    'Remove -R before joining',
    'Net GMV since launch, Rs',
    (SELECT gmv FROM sales),
    (SELECT gmv FROM sales) - (SELECT sum(refund_amount) FROM refunds WHERE since_launch)

UNION ALL SELECT 7, 'Refunds are stamped 6 hours late (day or night)',
    'Compared each refund''s time with its order''s time',
    (SELECT count(*) FROM refunds WHERE is_night <> (hour(refunded_at) < 4)),
    'Use the order''s hour',
    'Night refund rate since launch, %',
    (SELECT 100.0 * sum(refund_amount) FROM refunds
     WHERE refunded_at >= TIMESTAMP '2026-09-28' AND hour(refunded_at) < 4)
        / (SELECT gmv FROM night_sales),
    (SELECT 100.0 * sum(refund_amount) FROM refunds WHERE since_launch AND is_night)
        / (SELECT gmv FROM night_sales)

UNION ALL SELECT 8, 'Refunds are stamped 6 hours late (launch date)',
    'Refund falls after launch, its order before',
    (SELECT count(*) FROM refunds
     WHERE since_launch <> (refunded_at >= TIMESTAMP '2026-09-28')),
    'Use the order''s date',
    'Net GMV since launch, Rs',
    (SELECT gmv FROM sales) - (SELECT sum(refund_amount) FROM refunds
                               WHERE refunded_at >= TIMESTAMP '2026-09-28'),
    (SELECT gmv FROM sales) - (SELECT sum(refund_amount) FROM refunds WHERE since_launch)

UNION ALL SELECT 9, 'The promise differs: 15 minutes at night, 10 by day',
    'Listed promised_minutes by day and night',
    (SELECT count(*) FROM orders WHERE since_launch AND is_night),
    'Judge each order by its own promise',
    'Night on-time since launch, % (if judged on 10 minutes)',
    (SELECT 100.0 * avg((delivered_minutes <= 10)::INT) FROM orders WHERE since_launch AND is_night),
    (SELECT 100.0 * avg((delivered_minutes <= promised_minutes)::INT)
     FROM orders WHERE since_launch AND is_night)

UNION ALL SELECT 10, 'Only 16 of 28 stores open at night',
    'night_enabled in stores.csv',
    (SELECT count(*) FROM stores WHERE NOT night_enabled),
    'Charge the night cost to those 16 only',
    'Night store cost since launch, Rs',
    (SELECT count(*) * 56 * 2300 FROM stores),
    (SELECT count(*) * 56 * 2300 FROM stores WHERE night_enabled)
ORDER BY n;
