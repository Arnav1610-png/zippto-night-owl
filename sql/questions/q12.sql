-- Question: Experiment: how many night orders per assigned user did the free-delivery group and the control group place since launch, and what is the % lift?
-- Assumption: Divides by everyone assigned, including people who never ordered at night.
WITH per_group AS (
    SELECT
        e.experiment_group,
        count(DISTINCT e.customer_id) AS users,
        count(o.order_id) AS night_orders
    FROM experiment e
    LEFT JOIN orders o
        ON o.customer_id = e.customer_id AND o.since_launch AND o.is_night
    GROUP BY e.experiment_group
), rates AS (
    SELECT
        max(night_orders / users) FILTER (WHERE experiment_group = 'free_delivery') AS free_delivery,
        max(night_orders / users) FILTER (WHERE experiment_group = 'control') AS control
    FROM per_group
)
SELECT
    round(free_delivery, 4) AS free_delivery,
    round(control, 4) AS control,
    round(100.0 * (free_delivery / control - 1), 2) AS lift_pct
FROM rates;
