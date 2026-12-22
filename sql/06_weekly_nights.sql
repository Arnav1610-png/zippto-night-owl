-- Night orders by week, city and experiment group: the input to the forecast.
SELECT
    date_diff('day', DATE '2026-09-28', m.order_date) // 7 + 1 AS week,
    m.city,
    e.experiment_group,
    count(*) AS night_orders
FROM order_margin m
JOIN experiment e USING (customer_id)
WHERE m.is_night
GROUP BY ALL
ORDER BY week, city, experiment_group;
