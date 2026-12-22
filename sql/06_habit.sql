-- Day orders per person before and after launch, for people who did and did not
-- order at night. Both periods are 8 weeks, so the counts compare directly.
-- This is weaker than the experiment: people chose to order at night, so keen
-- customers end up in one group.
SELECT
    CASE WHEN night_orders > 0 THEN 'Ordered at night' ELSE 'Never ordered at night' END AS who,
    count(*) AS people,
    avg(pre_orders) AS day_orders_before,
    avg(day_orders) AS day_orders_after,
    avg(day_orders - pre_orders) AS change,
    stddev(day_orders - pre_orders) / sqrt(count(*)) AS change_error
FROM experiment_users
GROUP BY who
ORDER BY who DESC;
