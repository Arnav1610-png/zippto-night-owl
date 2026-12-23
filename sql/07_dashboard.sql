-- The small tables the dashboard loads instead of the 37 MB order file.
CREATE OR REPLACE TABLE app_orders AS
-- Before launch there were no nights, so those orders have no store cost.
WITH before_launch AS (
    SELECT o.order_id, c.margin_rate * (o.gmv - o.discount) + o.delivery_fee AS net_revenue,
           r.rider_cost_per_order AS rider_cost, c.packaging
    FROM orders o CROSS JOIN costs c JOIN rider_cost r ON r.hour = o.order_hour
    WHERE NOT o.since_launch
)
SELECT
    substr(o.customer_id, 2)::INTEGER AS customer,
    o.store_id,
    o.city,
    o.order_date,
    date_trunc('week', o.order_date)::DATE AS week_start,
    o.order_hour::TINYINT AS order_hour,
    CASE
        WHEN o.order_hour < 4 THEN '00-04' WHEN o.order_hour < 6 THEN '04-06'
        WHEN o.order_hour < 12 THEN '06-12' WHEN o.order_hour < 17 THEN '12-17'
        WHEN o.order_hour < 22 THEN '17-22' ELSE '22-24'
    END AS hour_band,
    o.is_night,
    o.since_launch,
    e.experiment_group,
    o.gmv::DOUBLE AS gmv,
    coalesce(m.refund_amount, 0)::DOUBLE AS refund_amount,
    coalesce(m.net_revenue, b.net_revenue)::DOUBLE AS net_revenue,
    coalesce(m.rider_cost, b.rider_cost)::DOUBLE AS rider_cost,
    coalesce(m.packaging, b.packaging)::DOUBLE AS packaging,
    coalesce(m.margin, b.net_revenue - b.rider_cost - b.packaging)::DOUBLE AS margin,
    coalesce(m.store_cost, 0)::DOUBLE AS store_cost,
    o.delivered_minutes,
    o.delivered_minutes <= o.promised_minutes AS on_time
FROM orders o
JOIN experiment e USING (customer_id)
LEFT JOIN order_margin m USING (order_id)
LEFT JOIN before_launch b USING (order_id)
ORDER BY o.city, o.store_id, o.order_date, o.order_id;

COPY app_orders TO 'app/data/orders.parquet' (FORMAT parquet, COMPRESSION zstd);
COPY (SELECT store_id, city, night, orders, store_cost FROM store_nights ORDER BY ALL)
    TO 'app/data/store_nights.parquet' (FORMAT parquet, COMPRESSION zstd);
COPY (SELECT substr(customer_id, 2)::INTEGER AS customer, city, experiment_group
      FROM experiment_users ORDER BY customer)
    TO 'app/data/people.parquet' (FORMAT parquet, COMPRESSION zstd);
