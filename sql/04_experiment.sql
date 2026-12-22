-- One row per person in the experiment, including people who never ordered at night.
-- Leaving those people out would compare only the keen ones, which is not a fair test.
CREATE OR REPLACE TABLE experiment_users AS
WITH before_launch AS (
    SELECT customer_id, count(*) AS orders, sum(gmv) AS gmv
    FROM orders WHERE NOT since_launch GROUP BY customer_id
), after_launch AS (
    SELECT
        customer_id,
        count(*) FILTER (WHERE is_night) AS night_orders,
        count(*) FILTER (WHERE NOT is_night) AS day_orders,
        -- Before store cost: the Rs 2,300 is paid whether or not this person orders.
        sum(margin + store_cost) FILTER (WHERE is_night) AS night_margin,
        sum(refund_margin_lost) FILTER (WHERE is_night) AS night_refund_margin_lost,
        sum(refund_amount) FILTER (WHERE is_night) AS night_refund_amount,
        sum(margin) FILTER (WHERE NOT is_night) AS day_margin
    FROM order_margin GROUP BY customer_id
)
SELECT
    e.customer_id,
    e.experiment_group,
    c.city,
    coalesce(b.orders, 0) AS pre_orders,
    coalesce(b.gmv, 0)::DOUBLE AS pre_gmv,
    coalesce(a.night_orders, 0) AS night_orders,
    coalesce(a.day_orders, 0) AS day_orders,
    coalesce(a.night_margin, 0)::DOUBLE AS night_margin,
    coalesce(a.night_refund_margin_lost, 0)::DOUBLE AS night_refund_margin_lost,
    coalesce(a.night_refund_amount, 0)::DOUBLE AS night_refund_amount,
    coalesce(a.day_margin, 0)::DOUBLE AS day_margin
FROM experiment e
JOIN customers c USING (customer_id)
LEFT JOIN before_launch b USING (customer_id)
LEFT JOIN after_launch a USING (customer_id);

-- Night orders for every person in every week since launch, with zeros kept in.
CREATE OR REPLACE TABLE experiment_weeks AS
WITH weekly AS (
    SELECT customer_id, date_diff('day', DATE '2026-09-28', order_date) // 7 + 1 AS week,
           count(*) AS night_orders
    FROM order_margin WHERE is_night GROUP BY ALL
)
SELECT u.customer_id, u.experiment_group, w.week, coalesce(k.night_orders, 0) AS night_orders
FROM experiment_users u
CROSS JOIN range(1, 9) AS w(week)
LEFT JOIN weekly k ON k.customer_id = u.customer_id AND k.week = w.week;
