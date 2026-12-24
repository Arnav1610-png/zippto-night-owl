"""Ask the data: answers questions from checked queries, or says it can't.

Without an API key, a question is matched to one of the queries below. Every meaningful word
must be understood, so "orders in Delhi" is declined instead of being answered as "orders".
With a key, Claude may write a read-only SELECT, which runs on a locked copy of the data.
"""
import re
import threading

import duckdb

import metrics

ROW_LIMIT = 200
TIME_LIMIT = 5  # seconds

# Phrases that mean one thing, rewritten as a word from the lists below. They are tried in this order.
PEOPLE = r"(customers?|users?|people|persons?|buyers?|shoppers?)"
PHRASES = [
    (rf"\bwhat (do|did) {PEOPLE} (order|buy)\b|\bhow many riders\b", "products"), (rf"\b(best|top|biggest|most loyal|which) {PEOPLE}\b|\b{PEOPLE} who order\b", "extreme"),
    # Did the people who order at night also order more by day? The fair test of that is the experiment.
    (rf"\bnight {PEOPLE} order (more|less|fewer) (often )?(during|in|by) (the )?day\b", "experiment day"),
    # In "do customers come back" the customers only do something. In "how many customers" they are what is counted.
    (rf"\b(do|does|did|can) (the |our |most |zippto )?{PEOPLE}\b", r"\1"),
    (r"[\u2019']s\b", ""), (r"\bon[- ]time\b", "ontime"), (r"\border (value|size)s?\b|\bbasket size\b", "basket"), (r"\bbreak(s|ing)?[- ]even\b", "breakeven"),
    (r"\bs(ben|mum|gur|hyd)\d\d\b", "store"), (r"\bkeep (a |the |one )?stores? open\b", "store"),
    (r"\b(after|past) midnight\b|\b(midnight|12 ?am) (to|and|till|until) 4 ?am\b", "night"),
    (r"\btop \d+\b", "top"), (r"\b(is|are|was) .*\bdeliver(y|ies) free\b", "fee"),
    (r"\bhow big\b.*\borders?\b|\b(bigger|smaller|larger) orders?\b|\borders? .*\b(bigger|smaller|larger)\b", "basket"), (r"\b(biggest|largest|smallest) (single |night |day )?orders?\b", "extreme"),
    (r"\b(delivery|average) times?\b|\bhow (long|much time)\b", "minutes"), (r"\bwhat time\b(?! is it)|\bwhen do\b|\bpeak( hours?| time)?\b|\brush hour\b", "hour"),
    (r"\bdays? of (the )?week\b", "weekday"), (r"\bweek \d\b", "week"), (r"\b(go|goes|going|gone|went) (up|down)\b", "trend"), (r"\bover time\b|\bweek by week\b", "week"), (r"\bhow often\b", "customers orders"),
    (r"\b(per|a|an average|each|every) (night|day)\b(?! orders?| deliver| customers?| stores?| margin| rider)", r"perdate \2"), (r"\bdaily\b", "perdate"), (r"\bnightly\b", "perdate night"),
    (r"\bhow many nights\b", "nightcount"), (r"\b(which|busiest|quietest|best|worst|what) (night|day)s?\b(?! orders?| deliver| customers?| stores?)", r"\1 date \2"),
    (r"\b(come|came|comes|coming) back\b|\breturning\b", "repeat"), (r"\bwhere (does|do|did) .*\bgo(es)?\b", "costs"), (r"\b(we|zippto) (really |actually )?keeps?\b", "revenue"),
    (r"\b(before|after|since|when) (the )?(launch|nights? (launched|began|started)|launched)\b(?<!since launch)", "prelaunch"),
    (r"\bwears? off\b|\bwore off\b|\blast(ed)?\W*$", "fading"),
]
# Words people use -> the idea they mean.
MEANINGS = {word: idea for idea, words in {
    "orders": "order orders ordered demand deliver delivers delivered delivery deliveries busiest busier busy quietest biggest largest smallest popular",
    "customers": "customer customers user users people person persons buyer buyers shopper shoppers", "overlap": "only both also",
    "sales": "gmv sales sold sell", "revenue": "revenue revenues", "net": "net", "basket": "aov basket value", "spend": "spend spends spent spending",
    "margin": "margin margins profit profits loss losses lose loses losing lost money earn earns earned profitable", "costs": "cost costs expenses rider riders packaging",
    "ontime": "late ontime punctual delayed", "time": "time", "minutes": "minutes fast faster fastest slow slower slowest long quick quickly",
    "refunds": "refund refunds refunded returned", "repeat": "repeat again return loyal retention", "share": "share percentage percent proportion",
    "city": "city cities bengaluru bangalore mumbai gurugram gurgaon hyderabad", "store": "store stores", "open": "open",
    "week": "week weekly weeks trend", "weekday": "weekday weekdays weekend weekends monday tuesday wednesday thursday friday saturday sunday mondays tuesdays wednesdays thursdays fridays saturdays sundays",
    "hour": "hour hours hourly band morning afternoon evening", "date": "date", "night": "night nights midnight", "day": "day days daytime", "nightcount": "nightcount", "perdate": "perdate",
    "extreme": "extreme", "products": "products",  # understood, but there is no query for them
    "breakeven": "breakeven", "before": "prelaunch hurt hurts replace replaced steal stole cannibalise cannibalize", "fading": "fading fade faded fades disappear disappeared vanish habit habits",
    "experiment": "experiment control free test lift group groups offer promotion",
}.items() for word in words.split()}
# Words that carry no meaning of their own here. Words like "not", "without" and "last" must stay out: they change the question.
FILLER = set("""a about an and any are as at average be been being but by build built can compare compared comparing did different difference do does doing done during each
even every for from came come get gets gives give go goes got had happen happened has have highest how i in into is it its just least less list lowest make makes making made many me
more most much my number of on or our out over overall per place placed please rank ranking rate rates really actually see show since launch some take takes tell than that the unique different fewest far close closest near run
split their them there these they this those to total try tried typical typically up down us use used usually vs versus want was we were what when where which who with work worked working
works zippto you your fewer count between across all need needs needed change changed affect affected increase increased effect required higher lower same doing
perform performing performance best better worst worse top bottom smaller bigger falling growing rising declining dropping shrinking getting fall fell fallen drop dropped grow grew rise rose""".split())
JUDGE = set("compare compared comparing best better worst worse top bottom doing perform performing performance".split())  # with nothing named to judge by, that is margin
TREND = set("falling growing rising declining dropping shrinking getting fall fell fallen drop dropped grow grew rise rose".split())
MEASURES = set("orders customers sales revenue basket spend margin costs ontime minutes refunds repeat share breakeven open nightcount experiment fading".split())

# Fair questions that no query can answer. The reply says where to look instead.
ELSEWHERE = [
    ("should stop pause shut keep recommend recommendation recommendations suggest suggestion advise advice worth decide decision strategy plan continue",
     'That is a judgement, not a number in the data. "The answer" page shows what each city should do, and why.'),
    ("why reason reasons explain cause causes caused",
     'The data shows what happened, not why. "Explore" shows where the money of a night order goes, and "Experiment" shows what free delivery changed.'),
    ("will future next forecast predict prediction expect expected tomorrow",
     'I only know orders that were already delivered. "The answer" page has a forecast for the next 4 weeks.'),
    ("calculate calculated calculation formula define defined definition mean means meaning",
     '"Explore" explains how its numbers are worked out, just under the number cards.'),
    ("would if", '"The answer" page shows what happens if everyone pays the night fee, and lets you try higher refund and discount costs.'),
]
FEES = "I have no query about fees, but the delivery fee is \u20b915 by day and \u20b925 at night. In the experiment, half the customers paid nothing at night."


class Query:
    def __init__(self, title, needs, allows, sql):
        self.title, self.needs, self.allows, self.sql = title, set(needs.split()), set(allows.split()), sql


DAY_NIGHT = "CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS time_of_day"
SINCE = "FROM orders WHERE since_launch"
BY_PART = "GROUP BY is_night ORDER BY is_night DESC"
OR_BOTH = "CASE WHEN GROUPING(is_night) = 1 THEN 'Both together' WHEN is_night THEN 'Night' ELSE 'Day' END AS time_of_day"
WITH_TOTAL = "GROUP BY GROUPING SETS ((is_night), ()) ORDER BY GROUPING(is_night), is_night DESC"
FADING = """SELECT o.week_start, round(100.0 * count(*) FILTER (WHERE o.experiment_group = 'free_delivery') / any_value(p.free), 2) AS free_orders_per_100_people,
       round(100.0 * count(*) FILTER (WHERE o.experiment_group = 'control') / any_value(p.control), 2) AS control_orders_per_100_people,
       round(100.0 * (count(*) FILTER (WHERE o.experiment_group = 'free_delivery') / any_value(p.free))
             / (count(*) FILTER (WHERE o.experiment_group = 'control') / any_value(p.control)) - 100, 1) AS lift_pct
FROM orders o, (SELECT count(*) FILTER (WHERE experiment_group = 'free_delivery') AS free, count(*) FILTER (WHERE experiment_group = 'control') AS control FROM people) p
WHERE o.since_launch AND o.is_night GROUP BY o.week_start ORDER BY o.week_start"""

GROUP_MARGIN = """SELECT p.experiment_group, count(DISTINCT p.customer) AS people,
       round(coalesce(sum(o.margin + o.store_cost), 0) / count(DISTINCT p.customer), 2) AS night_margin_per_person
FROM people p LEFT JOIN orders o ON o.customer = p.customer AND o.is_night
GROUP BY p.experiment_group ORDER BY p.experiment_group DESC"""

QUERIES = [
    Query("Orders by night and day", "orders", "night day",
          f"SELECT {OR_BOTH}, count(*) AS orders {SINCE} {WITH_TOTAL}"),
    Query("Orders by city", "orders city", "night day",
          f"SELECT city, count(*) AS orders, count(*) FILTER (WHERE is_night) AS night_orders {SINCE} GROUP BY city ORDER BY orders DESC"),
    Query("Night orders by week", "orders week", "night day",
          f"SELECT week_start, count(*) FILTER (WHERE is_night) AS night_orders, count(*) FILTER (WHERE NOT is_night) AS day_orders {SINCE} GROUP BY week_start ORDER BY week_start"),
    Query("Orders by hour, busiest first", "hour", "orders night day",
          f"SELECT order_hour AS hour, count(*) AS orders {SINCE} GROUP BY order_hour ORDER BY orders DESC"),
    Query("Orders per store-night", "orders store night", "",
          "SELECT store_id, city, round(avg(orders), 1) AS orders_per_night FROM store_nights GROUP BY store_id, city ORDER BY orders_per_night DESC"),
    Query("Orders on each night, busiest first", "date night orders", "",
          f"SELECT order_date AS night, count(*) AS night_orders {SINCE} AND is_night GROUP BY order_date ORDER BY night_orders DESC, night"),
    Query("Orders on each date, busiest first", "date day orders", "",
          f"SELECT order_date AS date, count(*) AS orders, count(*) FILTER (WHERE is_night) AS night_orders, count(*) FILTER (WHERE NOT is_night) AS day_orders {SINCE} GROUP BY order_date ORDER BY orders DESC, date"),
    Query("Day orders on an average day, before and since nights launched", "before", "orders day night",
          """SELECT CASE WHEN since_launch THEN 'Since launch' ELSE 'Before launch' END AS period, count(DISTINCT order_date) AS days, count(*) AS day_orders,
       round(count(*) / count(DISTINCT order_date), 1) AS day_orders_per_day
FROM orders WHERE NOT is_night GROUP BY since_launch ORDER BY since_launch"""),
    Query("An average night and an average day", "perdate", "orders customers sales margin night day",
          f"""SELECT {OR_BOTH},
       round(count(*) / count(DISTINCT order_date), 1) AS orders, round(count(DISTINCT (order_date, customer)) / count(DISTINCT order_date), 1) AS customers,
       round(sum(gmv) / count(DISTINCT order_date)) AS gmv, round(sum(margin) / count(DISTINCT order_date)) AS margin
{SINCE} {WITH_TOTAL}"""),
    Query("An average night in each city", "perdate city", "orders customers sales margin night",
          f"""SELECT city, round(count(*) / count(DISTINCT order_date), 1) AS orders, round(count(DISTINCT (order_date, customer)) / count(DISTINCT order_date), 1) AS customers,
       round(sum(gmv) / count(DISTINCT order_date)) AS gmv, round(sum(margin) / count(DISTINCT order_date)) AS margin
{SINCE} AND is_night GROUP BY city ORDER BY orders DESC"""),
    Query("Customers who ordered, by night and day", "customers", "orders night day share",
          f"""WITH everyone AS (SELECT count(DISTINCT customer) AS n {SINCE})
SELECT CASE WHEN GROUPING(is_night) = 1 THEN 'Night or day' WHEN is_night THEN 'Night' ELSE 'Day' END AS time_of_day,
       count(DISTINCT customer) AS customers, round(100.0 * count(DISTINCT customer) / any_value(everyone.n), 2) AS share_of_customers_pct,
       count(*) AS orders, round(count(*) / count(DISTINCT customer), 2) AS orders_per_customer
FROM orders, everyone WHERE since_launch {WITH_TOTAL}"""),
    Query("Customers who ordered, by city", "customers city", "orders night day share",
          f"""WITH everyone AS (SELECT count(DISTINCT customer) AS n, count(DISTINCT customer) FILTER (WHERE is_night) AS at_night {SINCE})
SELECT city, count(DISTINCT customer) AS customers, round(100.0 * count(DISTINCT customer) / any_value(everyone.n), 2) AS share_of_customers_pct,
       count(DISTINCT customer) FILTER (WHERE is_night) AS night_customers,
       round(100.0 * count(DISTINCT customer) FILTER (WHERE is_night) / any_value(everyone.at_night), 2) AS share_of_night_customers_pct,
       count(DISTINCT customer) FILTER (WHERE NOT is_night) AS day_customers
FROM orders, everyone WHERE since_launch GROUP BY city ORDER BY customers DESC"""),
    Query("Customers who order at night, by day or both", "customers overlap", "orders night day share",
          f"""WITH each_customer AS (SELECT customer, bool_or(is_night) AS at_night, bool_or(NOT is_night) AS by_day {SINCE} GROUP BY customer)
SELECT CASE WHEN at_night AND by_day THEN 'Both' WHEN at_night THEN 'Only at night' ELSE 'Only by day' END AS ordered,
       count(*) AS customers, round(100.0 * count(*) / sum(count(*)) OVER (), 2) AS share_of_customers_pct
FROM each_customer GROUP BY ordered ORDER BY customers DESC"""),
    Query("Night share of orders", "share", "night orders",
          f"SELECT round(100.0 * avg(is_night::INT), 2) AS night_share_pct {SINCE}"),
    Query("Night share of orders by city", "share city", "night orders",
          f"SELECT city, round(100.0 * avg(is_night::INT), 2) AS night_share_pct {SINCE} GROUP BY city ORDER BY night_share_pct DESC"),
    Query("Night share of sales", "share sales", "night orders",
          f"SELECT round(100.0 * sum(gmv) FILTER (WHERE is_night) / sum(gmv), 2) AS night_share_of_sales_pct {SINCE}"),
    Query("Sales (GMV) and sales after refunds, by city", "sales city", "net refunds",
          f"SELECT city, round(sum(gmv), 2) AS gmv, round(sum(gmv - refund_amount), 2) AS net_gmv {SINCE} GROUP BY city ORDER BY net_gmv DESC"),
    Query("Sales (GMV) and sales after refunds, by city", "sales net", "refunds",
          f"SELECT city, round(sum(gmv), 2) AS gmv, round(sum(gmv - refund_amount), 2) AS net_gmv {SINCE} GROUP BY city ORDER BY net_gmv DESC"),
    Query("Sales (GMV) by night and day", "sales", "night day orders",
          f"SELECT {OR_BOTH}, round(sum(gmv), 2) AS gmv {SINCE} {WITH_TOTAL}"),
    Query("Sales (GMV) and what Zippto keeps of them (net revenue), by night and day", "revenue", "sales net night day orders",
          f"SELECT {DAY_NIGHT}, round(sum(gmv), 2) AS gmv, round(sum(net_revenue), 2) AS net_revenue, round(avg(net_revenue), 2) AS net_revenue_per_order {SINCE} {BY_PART}"),
    Query("Sales (GMV) and what Zippto keeps of them (net revenue), by city", "revenue city", "sales net night orders",
          f"""SELECT city, round(sum(gmv), 2) AS gmv, round(sum(net_revenue), 2) AS net_revenue, round(sum(gmv) FILTER (WHERE is_night), 2) AS night_gmv,
       round(sum(net_revenue) FILTER (WHERE is_night), 2) AS night_net_revenue {SINCE} GROUP BY city ORDER BY gmv DESC"""),
    Query("Average order value by night and day", "basket", "orders night day",
          f"SELECT {DAY_NIGHT}, round(avg(gmv), 2) AS average_order_value {SINCE} GROUP BY is_night ORDER BY is_night DESC"),
    Query("Average order value by city", "basket city", "orders night day",
          f"SELECT city, {DAY_NIGHT}, round(avg(gmv), 2) AS average_order_value {SINCE} GROUP BY city, is_night ORDER BY city, is_night DESC"),
    Query("What a customer spends in 8 weeks and on one order, by night and day", "spend", "customers orders night day",
          f"SELECT {DAY_NIGHT}, round(sum(gmv) / count(DISTINCT customer), 2) AS spent_per_customer, round(avg(gmv), 2) AS spent_per_order {SINCE} {BY_PART}"),
    Query("Margin per order by night and day", "margin", "orders night day",
          f"SELECT {DAY_NIGHT}, round(avg(margin), 2) AS margin_per_order, round(sum(margin)) AS total_margin {SINCE} GROUP BY is_night ORDER BY is_night DESC"),
    Query("Night margin per order by city", "margin city", "orders night",
          f"SELECT city, round(avg(margin), 2) AS margin_per_night_order, round(sum(margin)) AS total_night_margin {SINCE} AND is_night GROUP BY city ORDER BY margin_per_night_order"),
    Query("Margin per order by hour band", "margin hour", "orders night day",
          f"SELECT hour_band, round(avg(margin), 2) AS margin_per_order, count(*) AS orders {SINCE} GROUP BY hour_band ORDER BY hour_band"),
    Query("Night margin per order by store", "margin store", "orders night",
          f"SELECT store_id, city, round(avg(margin), 2) AS margin_per_night_order {SINCE} AND is_night GROUP BY store_id, city ORDER BY margin_per_night_order"),
    Query("Margin of each night, all stores together", "margin date night", "orders",
          f"SELECT order_date AS night, round(sum(margin)) AS night_margin, count(*) AS night_orders {SINCE} AND is_night GROUP BY order_date ORDER BY night_margin"),
    Query("Margin of each date, night and day together", "margin date day", "orders",
          f"SELECT order_date AS date, round(sum(margin) FILTER (WHERE is_night)) AS night_margin, round(sum(margin) FILTER (WHERE NOT is_night)) AS day_margin, round(sum(margin)) AS total_margin {SINCE} GROUP BY order_date ORDER BY total_margin"),
    Query("Nights that lost money, by store", "nightcount margin", "store city night",
          f"""SELECT store_id, city, count(*) AS nights, count(*) FILTER (WHERE margin < 0) AS nights_with_a_loss
FROM (SELECT store_id, city, order_date, sum(margin) AS margin {SINCE} AND is_night GROUP BY store_id, city, order_date)
GROUP BY store_id, city ORDER BY nights_with_a_loss DESC, store_id"""),
    Query("What an average order brings in and costs, by night and day", "costs", "orders night day margin revenue spend",
          f"""SELECT {DAY_NIGHT}, round(avg(net_revenue), 2) AS zippto_keeps, round(avg(rider_cost), 2) AS rider, round(avg(packaging), 2) AS packaging,
       round(avg(store_cost), 2) AS night_store, round(avg(margin), 2) AS left_over {SINCE} {BY_PART}"""),
    Query("What the night stores cost, by city", "costs store", "night city",
          """SELECT city, count(DISTINCT store_id) AS night_stores, max(store_cost) AS cost_per_store_per_night, sum(store_cost) AS total_cost_in_8_weeks
FROM store_nights GROUP BY city ORDER BY city"""),
    Query("Stores, and how many are open at night, by city", "store", "open night day city",
          f"""SELECT city, count(DISTINCT store_id) AS stores, count(DISTINCT store_id) FILTER (WHERE is_night) AS open_at_night,
       string_agg(DISTINCT store_id, ', ' ORDER BY store_id) FILTER (WHERE is_night) AS night_stores {SINCE} GROUP BY city ORDER BY city"""),
    Query("Orders each store needs per night to break even, at today's fees", "breakeven", "orders night city store margin",
          f"""WITH earned AS (
    SELECT city, avg(margin + store_cost) AS margin_before_store_cost {SINCE} AND is_night GROUP BY city)
SELECT city, round(avg(orders), 1) AS orders_per_store_night,
       round(2300 / any_value(margin_before_store_cost), 1) AS orders_needed
FROM store_nights JOIN earned USING (city) GROUP BY city ORDER BY orders_per_store_night DESC"""),
    Query("On-time % by night and day", "ontime", "orders night day time share",
          f"SELECT {DAY_NIGHT}, round(100.0 * avg(on_time::INT), 2) AS on_time_pct, round(100.0 * avg((NOT on_time)::INT), 2) AS late_pct, count(*) FILTER (WHERE NOT on_time) AS late_orders, round(avg(delivered_minutes), 2) AS average_minutes {SINCE} GROUP BY is_night ORDER BY is_night DESC"),
    Query("Average delivery minutes by night and day", "minutes", "orders night day time",
          f"SELECT {DAY_NIGHT}, round(avg(delivered_minutes), 2) AS average_minutes {SINCE} GROUP BY is_night ORDER BY is_night DESC"),
    Query("On-time % by city", "ontime city", "orders night day time share",
          f"SELECT city, {DAY_NIGHT}, round(100.0 * avg(on_time::INT), 2) AS on_time_pct {SINCE} GROUP BY city, is_night ORDER BY city, is_night DESC"),
    Query("Refund rate by night and day", "refunds", "orders night day sales share margin",
          f"SELECT {DAY_NIGHT}, round(100.0 * sum(refund_amount) / sum(gmv), 2) AS refund_rate_pct, round(100.0 * avg((refund_amount > 0)::INT), 2) AS orders_refunded_pct, count(*) FILTER (WHERE refund_amount > 0) AS orders_refunded {SINCE} GROUP BY is_night ORDER BY is_night DESC"),
    Query("Refund rate by city", "refunds city", "orders night day share",
          f"SELECT city, {DAY_NIGHT}, round(100.0 * sum(refund_amount) / sum(gmv), 2) AS refund_rate_pct {SINCE} GROUP BY city, is_night ORDER BY city, is_night DESC"),
    Query("Night repeat rate", "repeat night", "orders customers share",
          f"""SELECT round(100.0 * count(*) FILTER (WHERE n >= 2) / count(*), 2) AS repeat_rate_pct, count(*) AS night_customers, count(*) FILTER (WHERE n >= 2) AS came_back
FROM (SELECT customer, count(*) AS n {SINCE} AND is_night GROUP BY customer)"""),
    Query("Repeat rate, by night and day", "repeat", "orders night day customers share",
          f"""WITH counted AS (SELECT CASE WHEN GROUPING(is_night) = 1 THEN 'Night or day' WHEN is_night THEN 'Night' ELSE 'Day' END AS time_of_day, customer, count(*) AS n
    {SINCE} GROUP BY GROUPING SETS ((is_night, customer), (customer)))
SELECT time_of_day, round(100.0 * count(*) FILTER (WHERE n >= 2) / count(*), 2) AS repeat_rate_pct, count(*) AS customers, count(*) FILTER (WHERE n >= 2) AS came_back
FROM counted GROUP BY time_of_day ORDER BY time_of_day DESC"""),
    Query("Repeat rate, by city", "repeat city", "orders night day customers share",
          f"""WITH counted AS (SELECT city, customer, count(*) AS n, count(*) FILTER (WHERE is_night) AS nights, count(*) FILTER (WHERE NOT is_night) AS days {SINCE} GROUP BY city, customer)
SELECT city, round(100.0 * count(*) FILTER (WHERE n >= 2) / count(*), 2) AS repeat_rate_pct, count(*) FILTER (WHERE n >= 2) AS came_back,
       round(100.0 * count(*) FILTER (WHERE nights >= 2) / count(*) FILTER (WHERE nights >= 1), 2) AS night_repeat_rate_pct,
       round(100.0 * count(*) FILTER (WHERE days >= 2) / count(*) FILTER (WHERE days >= 1), 2) AS day_repeat_rate_pct
FROM counted GROUP BY city ORDER BY repeat_rate_pct DESC"""),
    Query("Night orders per person, by experiment group", "experiment", "orders night customers",
          """SELECT p.experiment_group, count(DISTINCT p.customer) AS people, count(o.customer) AS night_orders,
       round(count(o.customer) / count(DISTINCT p.customer), 4) AS night_orders_per_person, round(100.0 * count(DISTINCT o.customer) / count(DISTINCT p.customer), 2) AS tried_nights_pct
FROM people p LEFT JOIN orders o ON o.customer = p.customer AND o.is_night
GROUP BY p.experiment_group ORDER BY p.experiment_group DESC"""),
    Query("Day orders per person, by experiment group", "experiment day", "orders customers",
          """SELECT p.experiment_group, count(DISTINCT p.customer) AS people,
       round(count(o.customer) / count(DISTINCT p.customer), 3) AS day_orders_per_person
FROM people p LEFT JOIN orders o ON o.customer = p.customer AND NOT o.is_night AND o.since_launch
GROUP BY p.experiment_group ORDER BY p.experiment_group DESC"""),
    Query("Night margin per person before store cost, by experiment group", "experiment margin", "orders night customers", GROUP_MARGIN),
    Query("What free delivery cost: night margin per person before store cost, by experiment group", "experiment costs", "orders night customers margin", GROUP_MARGIN),
    Query("Average night order value, by experiment group", "experiment basket", "orders night customers",
          f"SELECT experiment_group, round(avg(gmv), 2) AS average_order_value, count(*) AS night_orders {SINCE} AND is_night GROUP BY experiment_group ORDER BY experiment_group DESC"),
    Query("What free delivery added to night orders, by city", "experiment city", "orders night customers",
          """WITH each_group AS (SELECT p.city, p.experiment_group, count(o.customer) / count(DISTINCT p.customer) AS per_person
    FROM people p LEFT JOIN orders o ON o.customer = p.customer AND o.is_night GROUP BY p.city, p.experiment_group)
SELECT city, round(any_value(per_person) FILTER (WHERE experiment_group = 'free_delivery'), 4) AS free_orders_per_person,
       round(any_value(per_person) FILTER (WHERE experiment_group = 'control'), 4) AS control_orders_per_person,
       round(100.0 * any_value(per_person) FILTER (WHERE experiment_group = 'free_delivery') / any_value(per_person) FILTER (WHERE experiment_group = 'control') - 100, 1) AS lift_pct
FROM each_group GROUP BY city ORDER BY lift_pct DESC"""),
    Query("What free delivery added to night orders, week by week", "fading", "experiment orders night week customers", FADING),
    Query("What free delivery added to night orders, week by week", "experiment week", "orders night customers", FADING),
]

# The other pairs of a measure and a way to split it, all worked out in the same way.
_MEASURES = [
    ("orders", "Orders", "orders", "count(*){when}"), ("customers", "Customers who ordered", "customers", "count(DISTINCT customer){when}"),
    ("sales", "Sales (GMV)", "gmv", "round(sum(gmv){when}, 2)"), ("basket", "Average order value", "order_value", "round(avg(gmv){when}, 2)"),
    ("margin", "Margin per order", "margin_per_order", "round(avg(margin){when}, 2)"), ("ontime", "On-time %", "on_time_pct", "round(100.0 * avg(on_time::INT){when}, 2)"),
    ("minutes", "Average delivery minutes", "minutes", "round(avg(delivered_minutes){when}, 2)"),
    ("refunds", "Refund rate", "refund_rate_pct", "round(100.0 * sum(refund_amount){when} / sum(gmv){when}, 2)"),
]
_SPLITS = [
    ("city", "city", "city", "city", ""), ("store", "store", "store_id, city", "store_id, city", ""),  # no order given: the highest comes first
    ("week", "week", "week_start", "week_start", "week_start"),
    ("weekday", "day of the week", "dayname(order_date) AS weekday", "weekday, isodow(order_date)", "isodow(order_date)"),
]
for _idea, _name, _column, _sum in _MEASURES:
    for _split, _by, _show, _group, _order in _SPLITS:
        if any(q.needs == {_idea, _split} and "day" in q.allows for q in QUERIES):
            continue
        # Someone who orders at night and by day is one customer, so customers also need a total of their own.
        _total = f"{_sum.format(when='')} AS {_column}, " if _idea in ("customers", "orders") else ""
        QUERIES.append(Query(f"{_name} by {_by}, night and day", f"{_idea} {_split}", "orders night day" + (" time share" if _idea == "ontime" else ""),
                             f"SELECT {_show}, {_total}{_sum.format(when=' FILTER (WHERE is_night)')} AS night_{_column},\n"
                             f"       {_sum.format(when=' FILTER (WHERE NOT is_night)')} AS day_{_column}\n{SINCE} GROUP BY {_group} ORDER BY {_order or (_column if _total else 'night_' + _column) + ' DESC NULLS LAST'}"))

EXAMPLES = ["Which city loses the most money at night?", "How many orders does each store need to break even?",
            "Are night deliveries on time?", "Did free delivery change day orders?"]


def match(question):
    """Return (query, None) or (None, reason it was declined)."""
    text = question.lower()
    for pattern, meaning in PHRASES:
        text = re.sub(pattern, meaning, text)
    words = re.findall(r"[a-z]+|\d+", text)
    for asked, reply in ELSEWHERE:
        if set(asked.split()) & set(words):
            return None, reply
    fees = {"fee", "fees"} & set(words)
    unknown = [w for w in words if w not in MEANINGS and w not in FILLER and w not in fees]
    if unknown:
        return None, f"I don't know what \"{unknown[0]}\" refers to in this data."
    if fees:
        return None, FEES
    ideas = {MEANINGS[w] for w in words if w in MEANINGS}
    if TREND & set(words) and not ideas & {"before", "experiment", "fading"}:
        ideas.add("week")
    if not ideas & MEASURES and (JUDGE & set(words) or "how much" in text and {"make", "making", "made"} & set(words)):
        ideas.add("margin")
    if ideas & {"store", "breakeven", "costs"}:  # these already answer for one night or one order
        ideas.discard("perdate")
    if "busiest" in words and ideas <= {"orders", "night", "day"}:
        ideas.add("hour")
    fits = [q for q in QUERIES if q.needs <= ideas and ideas <= q.needs | q.allows]
    if not fits:
        return None, "I don't have a checked query for that combination."
    query = max(fits, key=lambda q: len(q.needs))
    # The margin lists start with the worst. When the question is about the best, turn them around.
    good = {"best", "better", "top", "highest", "profitable", "profit", "earn", "earns", "make", "makes"} & set(words)
    if good and not {"lose", "loses", "losing", "lost", "loss", "losses"} & set(words) and query.sql.endswith(("margin_per_night_order", "night_margin", "total_margin")):
        query = Query(query.title, "", "", query.sql + " DESC")
    return query, None


def locked_copy():
    """A separate copy of the data that can't open files, reach the internet or change its settings."""
    con = metrics.connect()
    con.execute("SET enable_external_access = false")
    con.execute("SET lock_configuration = true")
    return con


def run_select(con, sql):
    """Run one SELECT with a row limit and a time limit. Anything else is refused."""
    statements = duckdb.extract_statements(sql)
    if len(statements) != 1 or statements[0].type != duckdb.StatementType.SELECT:
        raise ValueError("Only a single SELECT query is allowed.")
    query = statements[0].query.strip().rstrip(";")
    cursor = con.cursor()
    timer = threading.Timer(TIME_LIMIT, cursor.interrupt)
    timer.start()
    try:
        return cursor.execute(f"SELECT * FROM (\n{query}\n) LIMIT {ROW_LIMIT}").df()
    finally:
        timer.cancel()
        cursor.close()


TABLES = """You answer questions about Zippto, a 10-minute grocery app, by writing one DuckDB SELECT query.

Tables:
- orders: one row per delivered order, 3 August to 22 November 2026. Columns: customer (integer), store_id, city
  ('Bengaluru', 'Mumbai', 'Gurugram', 'Hyderabad'), order_date, week_start, order_hour (0-23, Indian time),
  hour_band ('00-04', '06-12', '12-17', '17-22', '22-24'), is_night (00:00-04:00), since_launch (on or after
  28 September 2026), experiment_group ('free_delivery' or 'control', only meaningful since launch), gmv,
  refund_amount, margin (after store cost), store_cost, delivered_minutes, on_time.
- store_nights: one row per night store per night since launch. Columns: store_id, city, night, orders, store_cost.
- people: everyone in the experiment. Columns: customer, city, experiment_group.

Rules:
- Use since_launch = true unless the question asks about the time before launch.
- For results per person in the experiment, start from people, so those with no orders count as zero.
- Work out ratios as a total divided by a total.
- If these tables cannot answer the question, set can_answer to false, leave sql empty and give the reason in one
  plain sentence. Do not guess, and do not answer a different question."""


def ask_claude(question, api_key):
    """Ask Claude for a query. Returns (sql, None) or (None, reason)."""
    import anthropic
    from pydantic import BaseModel, ValidationError

    class Answer(BaseModel):
        can_answer: bool
        sql: str
        reason: str

    client = anthropic.Anthropic(api_key=api_key, timeout=60.0)
    try:
        response = client.beta.messages.parse(
            model="claude-opus-5-6",
            max_tokens=16000,
            output_config={"effort": "low"},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            system=TABLES,
            messages=[{"role": "user", "content": question}],
            output_format=Answer,
        )
    except ValidationError:
        return None, "The AI's reply was cut short. Please try again."
    except anthropic.AuthenticationError:
        return None, "The API key was not accepted."
    except anthropic.RateLimitError:
        return None, "The AI is busy. Please try again in a minute."
    except anthropic.APIStatusError as error:
        return None, f"The AI service returned an error ({error.status_code})."
    except anthropic.APIConnectionError:
        return None, "The AI service could not be reached."
    if response.stop_reason != "end_turn" or response.parsed_output is None:
        return None, "The AI did not give a usable answer. Please try rewording the question."
    answer = response.parsed_output
    return (answer.sql, None) if answer.can_answer else (None, answer.reason)
