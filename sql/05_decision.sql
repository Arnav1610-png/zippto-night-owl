-- What a paying customer is worth at night, by city, from the control group.
-- The control group paid the fee throughout and was chosen at random, so it shows
-- what everyone would have done if everyone had paid.
SELECT
    u.city,
    count(*) AS all_users,
    count(*) FILTER (WHERE paid) AS control_users,
    avg(night_orders) FILTER (WHERE paid) AS orders_per_user,
    avg(night_margin) FILTER (WHERE paid) AS margin_per_user,
    stddev(night_margin) FILTER (WHERE paid) AS margin_spread,
    avg(night_margin - night_refund_margin_lost) FILTER (WHERE paid) AS margin_per_user_refund_22,
    stddev(night_margin - night_refund_margin_lost) FILTER (WHERE paid) AS margin_spread_refund_22,
    avg(night_margin - night_refund_amount) FILTER (WHERE paid) AS margin_per_user_refund_full,
    stddev(night_margin - night_refund_amount) FILTER (WHERE paid) AS margin_spread_refund_full,
    sum(night_margin) AS actual_margin,
    sum(night_margin - night_refund_margin_lost) AS actual_margin_refund_22,
    sum(night_margin - night_refund_amount) AS actual_margin_refund_full,
    any_value(s.store_nights) AS store_nights,
    any_value(s.store_cost) AS store_cost
FROM (SELECT *, experiment_group = 'control' AS paid FROM experiment_users) u
JOIN (SELECT city, count(*) AS store_nights, sum(store_cost) AS store_cost
      FROM store_nights GROUP BY city) s USING (city)
GROUP BY u.city
ORDER BY u.city;
