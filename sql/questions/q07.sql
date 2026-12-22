-- Question: Which city has the most negative contribution margin per night order?
-- Assumption: Same margin as question 6. The first row is the answer.
SELECT
    m.city,
    round((sum(m.margin) - coalesce(any_value(e.store_cost), 0)) / count(*), 2) AS margin_per_night_order
FROM order_margin m
LEFT JOIN empty_store_nights e USING (city)
WHERE m.is_night
GROUP BY m.city
ORDER BY margin_per_night_order;
