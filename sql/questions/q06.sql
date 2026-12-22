-- Question: What is the contribution margin per order for night and for day orders since launch?
-- Assumption: Refunds are not a cost here, because the definition does not list them. All 896 store-nights are charged, busy or not.
SELECT
    CASE WHEN is_night THEN 'night' ELSE 'day' END AS time_of_day,
    round((sum(margin)
           - CASE WHEN is_night
                  THEN (SELECT coalesce(sum(store_cost), 0) FROM empty_store_nights)
                  ELSE 0 END) / count(*), 2) AS margin_per_order
FROM order_margin
GROUP BY is_night
ORDER BY is_night DESC;
