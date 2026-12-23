-- People who ordered at night in the first 2 weeks: in how many of the next 6 weeks did
-- they order at night again, and did they order in week 8?
SELECT
    customer_id,
    experiment_group,
    count(*) FILTER (WHERE week >= 3 AND night_orders > 0) / 6 AS later_weeks,
    max((week = 8 AND night_orders > 0)::INT) AS ordered_in_week_8
FROM experiment_weeks
GROUP BY customer_id, experiment_group
HAVING sum(night_orders) FILTER (WHERE week <= 2) > 0;
