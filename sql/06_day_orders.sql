-- Day orders for each date, before and after nights began. If nights only moved orders
-- from the day, day orders would have fallen.
SELECT
    order_date,
    since_launch,
    count(*) AS day_orders,
    count(*) FILTER (WHERE order_hour >= 22) AS late_evening_orders
FROM orders
WHERE NOT is_night
GROUP BY order_date, since_launch
ORDER BY order_date;
