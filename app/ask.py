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

# Words people use -> the idea they mean.
MEANINGS = {
    "order": "orders", "orders": "orders", "delivery": "orders", "deliveries": "orders",
    "gmv": "sales", "sales": "sales", "net": "net", "aov": "basket", "basket": "basket", "value": "basket",
    "margin": "margin", "profit": "margin", "loss": "margin", "lose": "margin", "losing": "margin",
    "money": "margin", "earn": "margin", "earns": "margin", "profitable": "margin",
    "time": "time", "late": "ontime", "ontime": "ontime", "punctual": "ontime",
    "minutes": "minutes", "fast": "minutes", "slow": "minutes", "slower": "minutes", "long": "minutes",
    "refund": "refunds", "refunds": "refunds", "refunded": "refunds",
    "repeat": "repeat", "again": "repeat", "return": "repeat",
    "share": "share", "percentage": "share", "percent": "share", "proportion": "share",
    "city": "city", "cities": "city", "bengaluru": "city", "bangalore": "city", "mumbai": "city",
    "gurugram": "city", "gurgaon": "city", "hyderabad": "city",
    "store": "store", "stores": "store", "week": "week", "weekly": "week", "weeks": "week",
    "hour": "hour", "hours": "hour", "busiest": "hour", "band": "hour",
    "night": "night", "nights": "night", "midnight": "night", "day": "day", "days": "day", "daytime": "day",
    "break": "breakeven", "even": "breakeven", "breakeven": "breakeven",
    "experiment": "experiment", "control": "experiment", "free": "experiment", "test": "experiment",
    "lift": "experiment", "group": "experiment", "groups": "experiment", "fee": "experiment",
}
# Words that carry no meaning of their own here.
FILLER = set("""a an and are at average be been by can compare compared did do does each every for from get give
had has have highest how i in is it its lowest make makes many me most much of on or our over per place placed
rate rates show since launch tell than that the their them there these they this to total us user users vs was we
were what when which who with worst best zippto you your least less more number count customer customers person
people between across all list rank ranking need needs needed change changed affect affected increase effect required""".split())


class Query:
    def __init__(self, title, needs, allows, sql):
        self.title, self.needs, self.allows, self.sql = title, set(needs.split()), set(allows.split()), sql


DAY_NIGHT = "CASE WHEN is_night THEN 'Night' ELSE 'Day' END AS time_of_day"
SINCE = "FROM orders WHERE since_launch"

QUERIES = [
    Query("Orders by night and day", "orders", "night day",
          f"SELECT {DAY_NIGHT}, count(*) AS orders {SINCE} GROUP BY is_night ORDER BY is_night DESC"),
    Query("Orders by city", "orders city", "night day",
          f"SELECT city, count(*) AS orders, count(*) FILTER (WHERE is_night) AS night_orders {SINCE} GROUP BY city ORDER BY orders DESC"),
    Query("Night orders by week", "orders week", "night day",
          f"SELECT week_start, count(*) FILTER (WHERE is_night) AS night_orders, count(*) FILTER (WHERE NOT is_night) AS day_orders {SINCE} GROUP BY week_start ORDER BY week_start"),
    Query("Orders by hour, busiest first", "hour", "orders night day",
          f"SELECT order_hour AS hour, count(*) AS orders {SINCE} GROUP BY order_hour ORDER BY orders DESC"),
    Query("Orders per store-night", "orders store", "night",
          "SELECT store_id, city, round(avg(orders), 1) AS orders_per_night FROM store_nights GROUP BY store_id, city ORDER BY orders_per_night DESC"),
    Query("Night share of orders", "share", "night orders",
          f"SELECT round(100.0 * avg(is_night::INT), 2) AS night_share_pct {SINCE}"),
    Query("Night share of orders by city", "share city", "night orders",
          f"SELECT city, round(100.0 * avg(is_night::INT), 2) AS night_share_pct {SINCE} GROUP BY city ORDER BY night_share_pct DESC"),
    Query("Sales (GMV) and sales after refunds, by city", "sales", "net city refunds",
          f"SELECT city, round(sum(gmv), 2) AS gmv, round(sum(gmv - refund_amount), 2) AS net_gmv {SINCE} GROUP BY city ORDER BY net_gmv DESC"),
    Query("Sales (GMV) by night and day", "sales", "night day",
          f"SELECT {DAY_NIGHT}, round(sum(gmv), 2) AS gmv {SINCE} GROUP BY is_night ORDER BY is_night DESC"),
    Query("Average order value by night and day", "basket", "orders night day",
          f"SELECT {DAY_NIGHT}, round(avg(gmv), 2) AS average_order_value {SINCE} GROUP BY is_night ORDER BY is_night DESC"),
    Query("Average order value by city", "basket city", "orders night day",
          f"SELECT city, {DAY_NIGHT}, round(avg(gmv), 2) AS average_order_value {SINCE} GROUP BY city, is_night ORDER BY city, is_night DESC"),
    Query("Margin per order by night and day", "margin", "orders night day",
          f"SELECT {DAY_NIGHT}, round(avg(margin), 2) AS margin_per_order, round(sum(margin)) AS total_margin {SINCE} GROUP BY is_night ORDER BY is_night DESC"),
    Query("Night margin per order by city", "margin city", "orders night",
          f"SELECT city, round(avg(margin), 2) AS margin_per_night_order, round(sum(margin)) AS total_night_margin {SINCE} AND is_night GROUP BY city ORDER BY margin_per_night_order"),
    Query("Margin per order by hour band", "margin hour", "orders night day",
          f"SELECT hour_band, round(avg(margin), 2) AS margin_per_order, count(*) AS orders {SINCE} GROUP BY hour_band ORDER BY hour_band"),
    Query("Night margin per order by store", "margin store", "orders night",
          f"SELECT store_id, city, round(avg(margin), 2) AS margin_per_night_order {SINCE} AND is_night GROUP BY store_id, city ORDER BY margin_per_night_order"),
    Query("Orders each store needs per night to break even, at today's fees", "breakeven", "orders night city store margin",
          f"""WITH earned AS (
    SELECT city, avg(margin + store_cost) AS margin_before_store_cost {SINCE} AND is_night GROUP BY city)
SELECT city, round(avg(orders), 1) AS orders_per_store_night,
       round(2300 / any_value(margin_before_store_cost), 1) AS orders_needed
FROM store_nights JOIN earned USING (city) GROUP BY city ORDER BY orders_per_store_night DESC"""),
    Query("On-time % by night and day", "ontime", "orders night day time",
          f"SELECT {DAY_NIGHT}, round(100.0 * avg(on_time::INT), 2) AS on_time_pct, round(avg(delivered_minutes), 2) AS average_minutes {SINCE} GROUP BY is_night ORDER BY is_night DESC"),
    Query("Average delivery minutes by night and day", "minutes", "orders night day time",
          f"SELECT {DAY_NIGHT}, round(avg(delivered_minutes), 2) AS average_minutes {SINCE} GROUP BY is_night ORDER BY is_night DESC"),
    Query("On-time % by city", "ontime city", "orders night day time",
          f"SELECT city, {DAY_NIGHT}, round(100.0 * avg(on_time::INT), 2) AS on_time_pct {SINCE} GROUP BY city, is_night ORDER BY city, is_night DESC"),
    Query("Refund rate by night and day", "refunds", "orders night day sales",
          f"SELECT {DAY_NIGHT}, round(100.0 * sum(refund_amount) / sum(gmv), 2) AS refund_rate_pct {SINCE} GROUP BY is_night ORDER BY is_night DESC"),
    Query("Refund rate by city", "refunds city", "orders night day",
          f"SELECT city, {DAY_NIGHT}, round(100.0 * sum(refund_amount) / sum(gmv), 2) AS refund_rate_pct {SINCE} GROUP BY city, is_night ORDER BY city, is_night DESC"),
    Query("Night repeat rate", "repeat", "night orders",
          f"""SELECT round(100.0 * count(*) FILTER (WHERE n >= 2) / count(*), 2) AS repeat_rate_pct, count(*) AS night_customers
FROM (SELECT customer, count(*) AS n {SINCE} AND is_night GROUP BY customer)"""),
    Query("Night orders per person, by experiment group", "experiment", "orders night",
          """SELECT p.experiment_group, count(DISTINCT p.customer) AS people, count(o.customer) AS night_orders,
       round(count(o.customer) / count(DISTINCT p.customer), 4) AS night_orders_per_person
FROM people p LEFT JOIN orders o ON o.customer = p.customer AND o.is_night
GROUP BY p.experiment_group ORDER BY p.experiment_group DESC"""),
    Query("Day orders per person, by experiment group", "experiment day", "orders",
          """SELECT p.experiment_group, count(DISTINCT p.customer) AS people,
       round(count(o.customer) / count(DISTINCT p.customer), 3) AS day_orders_per_person
FROM people p LEFT JOIN orders o ON o.customer = p.customer AND NOT o.is_night AND o.since_launch
GROUP BY p.experiment_group ORDER BY p.experiment_group DESC"""),
]

EXAMPLES = ["Which city loses the most money at night?", "How many orders does each store need to break even?",
            "Are night deliveries on time?", "Did free delivery change day orders?"]


def match(question):
    """Return (query, None) or (None, reason it was declined)."""
    text = question.lower().replace("on-time", "ontime").replace("on time", "ontime")
    text = text.replace("order value", "basket").replace("loses", "lose")
    words = re.findall(r"[a-z]+|\d+", text)
    unknown = [w for w in words if w not in MEANINGS and w not in FILLER]
    if unknown:
        return None, f"I don't know what \"{unknown[0]}\" refers to in this data."
    ideas = {MEANINGS[w] for w in words if w in MEANINGS}
    fits = [q for q in QUERIES if q.needs <= ideas and ideas <= q.needs | q.allows]
    if not fits:
        return None, "I don't have a checked query for that combination."
    return max(fits, key=lambda q: len(q.needs)), None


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
