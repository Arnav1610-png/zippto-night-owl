-- Works out what each order since launch earned or lost. Run it with: analysis/margin.py
-- Main results: store_nights (one row per open store per night) and order_margin.

CREATE OR REPLACE TABLE costs AS
SELECT
    gross_margin_on_goods AS margin_rate,
    packaging_cost_per_order AS packaging,
    night_store_cost_per_store_per_night_inr AS store_night_cost
FROM read_json('data/raw/cost_sheet.json');

-- 1. Every night-enabled store on every night since launch.
--    Built from the store list and the calendar, not from orders, so a night
--    with no orders would still be here and still cost money.
CREATE OR REPLACE TABLE store_nights AS
SELECT
    s.store_id,
    s.city,
    d.night::DATE AS night,
    count(o.order_id) AS orders,
    any_value(c.store_night_cost) AS store_cost
FROM stores s
CROSS JOIN generate_series(DATE '2026-09-28', DATE '2026-11-22', INTERVAL 1 DAY) AS d(night)
CROSS JOIN costs c
LEFT JOIN orders o
    ON o.store_id = s.store_id AND o.order_date = d.night::DATE AND o.is_night
WHERE s.night_enabled
GROUP BY s.store_id, s.city, d.night;

-- 2. One row per order, with each part of the margin in its own column.
CREATE OR REPLACE TABLE order_margin AS
SELECT
    o.order_id,
    o.customer_id,
    o.store_id,
    o.city,
    o.order_date,
    o.order_hour,
    o.is_night,
    CASE
        WHEN o.order_hour < 4 THEN '00-04'
        WHEN o.order_hour < 6 THEN '04-06'
        WHEN o.order_hour < 12 THEN '06-12'
        WHEN o.order_hour < 17 THEN '12-17'
        WHEN o.order_hour < 22 THEN '17-22'
        ELSE '22-24'
    END AS hour_band,
    o.gmv::DOUBLE AS gmv,
    o.discount::DOUBLE AS discount,
    o.delivery_fee::DOUBLE AS delivery_fee,
    c.margin_rate * (o.gmv - o.discount) + o.delivery_fee AS net_revenue,
    r.rider_cost_per_order AS rider_cost,
    c.packaging,
    -- A store-night's Rs 2,300 is shared equally by that night's orders.
    CASE WHEN o.is_night THEN n.store_cost / n.orders ELSE 0 END AS store_cost,
    coalesce(f.refund_amount, 0)::DOUBLE AS refund_amount,
    c.margin_rate * coalesce(f.refund_amount, 0) AS refund_margin_lost
FROM orders o
CROSS JOIN costs c
JOIN rider_cost r ON r.hour = o.order_hour
LEFT JOIN store_nights n
    ON o.is_night AND n.store_id = o.store_id AND n.night = o.order_date
LEFT JOIN refunds f ON f.order_id = o.order_id
WHERE o.since_launch;

ALTER TABLE order_margin ADD COLUMN margin DOUBLE;
UPDATE order_margin SET margin = net_revenue - rider_cost - packaging - store_cost;

-- 3. The cost of store-nights that had no orders to share it. The night margin
--    per order must include this, even though it turns out to be zero.
CREATE OR REPLACE VIEW empty_store_nights AS
SELECT city, count(*) AS nights, coalesce(sum(store_cost), 0) AS store_cost
FROM store_nights
WHERE orders = 0
GROUP BY city;
