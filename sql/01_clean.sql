-- Turns the raw files into clean tables. Run it with: analysis/clean.py
-- Main results: orders (delivered orders) and refunds (one row per refund).

-- 1. Load the raw orders as text, so nothing is guessed about the two time formats.
CREATE OR REPLACE TABLE raw_orders AS
SELECT * FROM read_csv('data/raw/orders.csv', all_varchar = true);

CREATE OR REPLACE TABLE stores AS
SELECT * FROM read_csv('data/raw/stores.csv');

CREATE OR REPLACE TABLE customers AS
SELECT * FROM read_csv('data/raw/customers.csv');

CREATE OR REPLACE TABLE experiment AS
SELECT * FROM read_csv('data/raw/experiment_assignment.csv');

CREATE OR REPLACE TABLE rider_cost AS
SELECT * FROM read_csv('data/raw/cost_rider_by_hour.csv');

-- 2. Every spelling found in the file, after lower-casing and trimming spaces.
CREATE OR REPLACE TABLE city_names (spelling VARCHAR, city VARCHAR);
INSERT INTO city_names VALUES
    ('bengaluru', 'Bengaluru'), ('bangalore', 'Bengaluru'), ('blr', 'Bengaluru'),
    ('mumbai', 'Mumbai'),       ('bombay', 'Mumbai'),
    ('gurugram', 'Gurugram'),   ('gurgaon', 'Gurugram'),
    ('hyderabad', 'Hyderabad'), ('hyd', 'Hyderabad');

-- 3. Fix the values. No rows are removed here.
CREATE OR REPLACE TABLE orders_fixed AS
SELECT
    o.order_id,
    o.customer_id,
    o.store_id,
    o.rider_id,
    c.city,
    -- A time ending in Z is UTC, and India is 5 hours 30 minutes ahead of UTC.
    -- The other times are already Indian time.
    CASE
        WHEN o.created_at LIKE '%Z'
        THEN strptime(o.created_at, '%Y-%m-%dT%H:%M:%SZ') + INTERVAL 330 MINUTE
        ELSE strptime(o.created_at, '%Y-%m-%d %H:%M:%S')
    END AS placed_at,
    o.source_system,
    o.status,
    o.gmv::DECIMAL(10, 2) AS gmv,
    o.discount::DECIMAL(10, 2) AS discount,
    o.delivery_fee::DECIMAL(10, 2) AS delivery_fee,
    o.promo_code,
    o.promised_minutes::INTEGER AS promised_minutes,
    o.delivered_minutes::DOUBLE AS delivered_minutes,
    o.is_test::BOOLEAN AS is_test
FROM raw_orders o
-- LEFT JOIN, so a spelling we missed shows up as an empty city instead of vanishing.
LEFT JOIN city_names c ON c.spelling = lower(trim(o.city));

-- 4. Keep one row per order_id. The copies agree on every value we use
--    (see 01_quality_checks.sql), so it does not matter which one is kept.
CREATE OR REPLACE TABLE orders_unique AS
SELECT * EXCLUDE (copy_number)
FROM (
    SELECT *, row_number() OVER (PARTITION BY order_id ORDER BY source_system) AS copy_number
    FROM orders_fixed
)
WHERE copy_number = 1;

-- 5. Delivered, real orders, with the day/night and launch labels used everywhere else.
CREATE OR REPLACE TABLE orders AS
SELECT
    * EXCLUDE (status, is_test),
    placed_at::DATE AS order_date,
    hour(placed_at) AS order_hour,
    hour(placed_at) < 4 AS is_night,
    placed_at >= TIMESTAMP '2026-09-28 00:00:00' AS since_launch
FROM orders_unique
WHERE status = 'DELIVERED' AND NOT is_test;

-- 6. Refunds. The ID is the order's ID plus '-R', so that is removed to find the order.
--    City, date and day/night come from the order, because the refund undoes that sale.
CREATE OR REPLACE TABLE refunds AS
SELECT
    o.order_id,
    -r.gmv AS refund_amount,
    r.placed_at AS refunded_at,
    o.customer_id,
    o.store_id,
    o.city,
    o.order_date,
    o.order_hour,
    o.is_night,
    o.since_launch
FROM orders_unique r
JOIN orders o ON o.order_id = replace(r.order_id, '-R', '')
WHERE r.status = 'REFUNDED';
