-- What each person was worth at night. The control group paid the fee throughout and was
-- chosen at random, so it shows what everyone would have done if everyone had paid.
SELECT
    city,
    experiment_group = 'control' AS paid,
    night_orders,
    night_margin,
    night_refund_amount,
    night_discount
FROM experiment_users;
