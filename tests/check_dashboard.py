"""Check the dashboard's numbers against the main tables, and test the chat and its safety limits.

Run analysis/run_all.py first.
"""
import json
import re
import sys
from datetime import date
from pathlib import Path

import duckdb

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "app"))
import ask
import metrics
import versions
from charts import rupees

full = duckdb.connect(str(ROOT / "data" / "zippto.duckdb"), read_only=True)
app = metrics.connect()
ran = failed = 0


def check(name, ok, note=""):
    global ran, failed
    ran += 1
    failed += not ok
    print(f"{'PASS' if ok else 'FAIL'}  {name}{note}")


# 1. Filters: the same question asked of the main tables, with the SQL written out by hand.
BASE = """
    WITH chosen AS (
        SELECT o.*, m.margin FROM orders o JOIN order_margin m USING (order_id)
        JOIN experiment e ON e.customer_id = o.customer_id WHERE {0}
    ), people AS (SELECT customer_id, count(*) AS n FROM chosen GROUP BY customer_id)
    SELECT count(*), sum(gmv), avg(gmv), avg(margin),
           (SELECT 100.0 * count(*) FILTER (WHERE n > 1) / count(*) FROM people),
           100.0 * count(*) FILTER (WHERE delivered_minutes <= promised_minutes) / count(*)
    FROM chosen"""
since = {"since_launch": [True]}
COMBINATIONS = [
    ("since launch, no other filter", {}, "TRUE"),
    ("Mumbai", {"city": ["Mumbai"]}, "o.city = 'Mumbai'"),
    ("nights in Hyderabad and Gurugram", {"city": ["Hyderabad", "Gurugram"], "hour_band": ["00-04"]},
     "o.city IN ('Hyderabad', 'Gurugram') AND o.order_hour < 4"),
    ("control group, evenings", {"experiment_group": ["control"], "hour_band": ["17-22"]},
     "e.experiment_group = 'control' AND o.order_hour BETWEEN 17 AND 21"),
    ("week of 2 November, Bengaluru nights", {"week_start": [date(2026, 11, 2)], "city": ["Bengaluru"], "hour_band": ["00-04"]},
     "o.order_date BETWEEN DATE '2026-11-02' AND DATE '2026-11-08' AND o.city = 'Bengaluru' AND o.is_night"),
    ("free delivery, last two weeks, 2 bands", {"week_start": [date(2026, 11, 9), date(2026, 11, 16)],
      "experiment_group": ["free_delivery"], "hour_band": ["00-04", "22-24"]},
     "o.order_date >= DATE '2026-11-09' AND e.experiment_group = 'free_delivery' AND (o.order_hour < 4 OR o.order_hour >= 22)"),
]
for name, filters, sql in COMBINATIONS:
    ours = list(metrics.headline(app, {**since, **filters}).values())
    direct = full.execute(BASE.format(sql)).fetchone()
    check(f"Filter: {name}", all(abs(float(a) - float(b)) < 0.005 for a, b in zip(ours, direct)), f" ({ours[0]:,} orders)")

rows = app.execute("SELECT is_night, avg(margin) FROM orders WHERE since_launch GROUP BY 1").fetchall()
check("Night and day margins match the report", {k: round(v, 2) for k, v in rows} == {True: -21.52, False: 97.17})

parts = metrics.night_parts(app, since)
check("Night bridge adds up to the margin", abs(sum(v for _, v in parts[:-1]) - parts[-1][1]) < 1e-6
      and round(parts[-1][1], 2) == -21.52)

# The drill-down: every city, store and night against the main tables, with and without other filters.
PLACES = """
    WITH chosen AS (
        SELECT o.*, m.margin FROM orders o JOIN order_margin m USING (order_id)
        JOIN experiment e ON e.customer_id = o.customer_id WHERE {0}
    ), people AS (SELECT {1} AS place, customer_id, count(*) AS n FROM chosen GROUP BY ALL),
    repeats AS (SELECT place, 100.0 * sum((n > 1)::INT) / count(*) AS repeat_rate FROM people GROUP BY place),
    nights AS (SELECT {1} AS place, store_id, order_date, count(*) AS orders, sum(margin) AS margin FROM chosen WHERE order_hour < 4 GROUP BY ALL),
    night AS (SELECT place, sum(margin) / sum(orders) AS margin, avg(orders) AS orders FROM nights GROUP BY place)
    SELECT c.{1}, count(*), sum(c.gmv), sum(c.gmv) / count(*), sum(c.margin) / count(*), any_value(r.repeat_rate),
           100.0 * count(*) FILTER (WHERE c.delivered_minutes <= c.promised_minutes) / count(*), any_value(night.margin), any_value(night.orders)
    FROM chosen c JOIN repeats r ON r.place = c.{1} LEFT JOIN night ON night.place = c.{1} GROUP BY c.{1}"""
DATES = """
    SELECT o.order_date, count(*), sum(o.gmv), sum(o.gmv) / count(*), sum(m.margin) / count(*),
           100.0 * count(*) FILTER (WHERE o.delivered_minutes <= o.promised_minutes) / count(*), sum(m.margin)
    FROM orders o JOIN order_margin m USING (order_id) JOIN experiment e ON e.customer_id = o.customer_id
    WHERE {0} AND o.order_hour < 4 GROUP BY 1"""


def same(table, direct):
    """The same rows with the same numbers, in any order. Empty matches empty."""
    ours = {str(row[0])[:10]: [None if v != v else float(v) for v in row[1:]] for row in table.itertuples(index=False)}
    theirs = {str(row[0])[:10]: [None if v is None else float(v) for v in row[1:]] for row in direct}
    return ours.keys() == theirs.keys() and len(ours) > 0 and all(
        (a is None and b is None) or (a is not None and b is not None and abs(a - b) < 0.005) for k in ours for a, b in zip(ours[k], theirs[k], strict=True))


for name, filters, sql in [COMBINATIONS[0], COMBINATIONS[2], COMBINATIONS[3], COMBINATIONS[5]]:
    for column in ("city", "store_id"):
        table = metrics.places(app, {**since, **filters}, column)
        check(f"Drill-down by {column.split('_')[0]}: {name}", same(table, full.execute(PLACES.format(sql, column)).fetchall()), f" ({len(table)} rows)")
for place, extra, sql in [("all cities", {}, "TRUE"), ("Hyderabad", {"city": ["Hyderabad"]}, "o.city = 'Hyderabad'"), ("SHYD02", {"store_id": ["SHYD02"]}, "o.store_id = 'SHYD02'"),
                          ("SBEN01, control group", {"store_id": ["SBEN01"], "experiment_group": ["control"]}, "o.store_id = 'SBEN01' AND e.experiment_group = 'control'")]:
    table = metrics.dates(app, {**since, **extra})
    check(f"Drill-down by night: {place}", same(table, full.execute(DATES.format(sql)).fetchall()), f" ({len(table)} nights)")

# 2. The chat: 8 questions it should answer, 4 it should decline.
ANSWERS = [
    ("Which city loses the most money at night?", "Night margin per order by city", "Hyderabad"),
    ("How many orders does each store need to break even?", "Orders each store needs per night to break even, at today's fees", "Bengaluru"),
    ("Are night deliveries on time?", "On-time % by night and day", 80.31),
    ("Did free delivery change day orders?", "Day orders per person, by experiment group", 3.454),
    ("What is the refund rate at night?", "Refund rate by night and day", 2.72),
    ("What is the average order value at night?", "Average order value by night and day", 475.08),
    ("What share of orders are at night?", "Night share of orders", 16.89),
    ("What is the night repeat rate?", "Night repeat rate", 85.72),
]
for question, title, expected in ANSWERS:
    query, reason = ask.match(question)
    ok = query is not None and query.title == title and expected in ask.run_select(app, query.sql).iloc[0].tolist()
    check(f"Chat answers: {question}", ok, "" if ok else f" ({query.title if query else reason})")
for question in ["How many orders came from Delhi?", "Will nights be profitable next year?",
                 "Why do customers order at night?", "What do competitors charge?"]:
    check(f"Chat declines: {question}", ask.match(question)[0] is None)

# Natural questions, and a number from the main tables that must be in the row named here. "" means the first row.
MAIN = "FROM orders o JOIN order_margin m USING (order_id) JOIN experiment e ON e.customer_id = o.customer_id WHERE o.since_launch"
one = lambda sql: float(full.execute(sql).fetchone()[0])
NIGHT, DAY = "o.order_hour < 4", "o.order_hour >= 4"
report = json.loads((ROOT / "app" / "data" / "results.json").read_text(encoding="utf-8"))["experiment"]
people = one(f"SELECT count(DISTINCT o.customer_id) {MAIN}")
night_people = one(f"SELECT count(DISTINCT o.customer_id) {MAIN} AND {NIGHT}")
NATURAL = [
    ("How many customers order at night?", "Night", night_people),
    ("What percentage of customers order at night?", "Night", 100 * night_people / people),
    ("How many orders per customer at night?", "Night", one(f"SELECT count(*) / count(DISTINCT o.customer_id) {MAIN} AND {NIGHT}")),
    ("How many customers do we have in total?", "Night or day", people),
    ("How many people order only at night?", "Only at night", one(f"SELECT count(*) FROM (SELECT 1 {MAIN} GROUP BY o.customer_id HAVING max(o.order_hour) < 4)")),
    ("Which city has the most customers?", "Bengaluru", one(f"SELECT count(DISTINCT o.customer_id) {MAIN} AND o.city = 'Bengaluru'")),
    ("What percentage of night customers are in Mumbai?", "Mumbai", 100 * one(f"SELECT count(DISTINCT o.customer_id) {MAIN} AND {NIGHT} AND o.city = 'Mumbai'") / night_people),
    ("How many orders per day?", "Day", one(f"SELECT count(*) / 56 {MAIN} AND {DAY}")),
    ("How much do we lose every night?", "Night", one(f"SELECT sum(m.margin) / 56 {MAIN} AND {NIGHT}")),
    ("What is our revenue at night?", "Night", one(f"SELECT sum(m.net_revenue) {MAIN} AND {NIGHT}")),
    ("How much revenue does each city make?", "Mumbai", one(f"SELECT sum(o.gmv) {MAIN} AND o.city = 'Mumbai'")),
    ("How much did we sell in total?", "Both together", one(f"SELECT sum(o.gmv) {MAIN}")),
    ("What share of sales is at night?", "", 100 * one(f"SELECT sum(o.gmv) {MAIN} AND {NIGHT}") / one(f"SELECT sum(o.gmv) {MAIN}")),
    ("How much do customers spend at night?", "Night", one(f"SELECT sum(o.gmv) / count(DISTINCT o.customer_id) {MAIN} AND {NIGHT}")),
    ("Are night orders smaller than day orders?", "Day", one(f"SELECT avg(o.gmv) {MAIN} AND {DAY}")),
    ("Which city is best?", "", one(f"SELECT max(margin) FROM (SELECT avg(m.margin) AS margin {MAIN} AND {NIGHT} GROUP BY o.city)")),
    ("Which is the worst store?", "", one(f"SELECT min(margin) FROM (SELECT avg(m.margin) AS margin {MAIN} AND {NIGHT} GROUP BY o.store_id)")),
    ("Which store makes the most money?", "", one(f"SELECT max(margin) FROM (SELECT avg(m.margin) AS margin {MAIN} AND {NIGHT} GROUP BY o.store_id)")),
    ("What was the worst night?", "", one(f"SELECT min(margin) FROM (SELECT sum(m.margin) AS margin {MAIN} AND {NIGHT} GROUP BY o.order_date)")),
    ("Which was our best day?", "", one(f"SELECT max(margin) FROM (SELECT sum(m.margin) AS margin {MAIN} GROUP BY o.order_date)")),
    ("Which night was the busiest?", "", one(f"SELECT max(n) FROM (SELECT count(*) AS n {MAIN} AND {NIGHT} GROUP BY o.order_date)")),
    ("What day had the most orders?", "", one(f"SELECT max(n) FROM (SELECT count(*) AS n {MAIN} GROUP BY o.order_date)")),
    ("What time do people order the most?", "", one(f"SELECT max(n) FROM (SELECT count(*) AS n {MAIN} GROUP BY o.order_hour)")),
    ("How many nights did SHYD02 lose money?", "SHYD02", 55),
    ("Which stores are open at night?", "Mumbai", 4),
    ("How much does a rider cost at night?", "Night", one(f"SELECT avg(m.rider_cost) {MAIN} AND {NIGHT}")),
    ("Where does the money go?", "Night", one(f"SELECT avg(m.store_cost) {MAIN} AND {NIGHT}")),
    ("How much does it cost to keep a store open at night?", "Mumbai", one("SELECT max(store_cost) FROM store_nights")),
    ("What is the delivery time at night?", "Night", one(f"SELECT avg(o.delivered_minutes) {MAIN} AND {NIGHT}")),
    ("What percentage of orders are late?", "Day", one(f"SELECT 100.0 * count(*) FILTER (WHERE o.delivered_minutes > o.promised_minutes) / count(*) {MAIN} AND {DAY}")),
    ("What percentage of orders are refunded?", "Night", one(f"SELECT 100.0 * count(*) FILTER (WHERE m.refund_amount > 0) / count(*) {MAIN} AND {NIGHT}")),
    ("Do customers come back?", "Night or day", one(f"SELECT 100.0 * count(*) FILTER (WHERE n > 1) / count(*) FROM (SELECT count(*) AS n {MAIN} GROUP BY o.customer_id)")),
    ("How many customers came back in each city?", "Mumbai", one(f"SELECT count(*) FROM (SELECT 1 {MAIN} AND o.city = 'Mumbai' GROUP BY o.customer_id HAVING count(*) > 1)")),
    ("Did night orders hurt day orders?", "Before launch", one("SELECT count(*) / count(DISTINCT order_date) FROM orders WHERE NOT since_launch")),
    ("Did the offer work?", "free_delivery", report["frequency"]["free"]),
    ("Did free delivery get more people to try nights?", "control", 100 * report["conversion"]["control"]),
    ("Do night customers order more during the day?", "free_delivery", report["day_orders"]["free"]),
    ("How much did free delivery cost?", "free_delivery", report["margin"]["free"]),
    ("Did free delivery increase the order value?", "control", report["aov"]["control"]),
    ("Did the test work in Mumbai?", "Mumbai", next(s["lift"] for s in report["segments"] if s["name"] == "Mumbai")),
    ("Did free delivery last?", "2026-11-16", report["weekly"][7]["lift"]),
    ("Did free delivery build a habit?", "2026-09-28", report["weekly"][0]["lift"]),
]
for question, name, expected in NATURAL:
    query, reason = ask.match(question)
    rows = [] if query is None else ask.run_select(app, query.sql).astype(object).values.tolist()
    row = next((row for row in rows if any(str(cell).startswith(name) for cell in row)), [])
    # Answers are rounded to 0 to 4 decimals, so the number must agree to the last digit that is shown.
    good = any(isinstance(cell, (int, float)) and any(round(expected, d) == round(cell, d) == cell for d in (0, 1, 2, 3, 4)) for cell in row)
    check(f"Chat understands: {question}", good, "" if good else f" ({query.title if query else reason}: {row}, expected {expected})")
for question, says in [
    ("Why do nights lose money?", '"Explore"'), ("Should we keep midnight delivery?", '"The answer"'), ("What do you recommend?", '"The answer"'), ("Is midnight delivery worth it?", '"The answer"'),
    ("What will orders be next month?", "forecast"), ("What if everyone paid the fee?", '"The answer"'), ("What is the delivery fee?", "\u20b925 at night"), ("How is margin calculated?", '"Explore"'),
    # Close to a question it knows, but not the same one. A wrong answer here would be worse than none.
    ("How many orders are not in Mumbai?", '"not"'), ("How many customers without free delivery?", '"without"'), ("How many orders last week?", '"last"'), ("How many orders came from Delhi?", '"delhi"'),
    ("What is the biggest order?", "combination"), ("Who is our best customer?", "combination"), ("Which customers spend the most?", "combination"), ("What do people buy at night?", "combination"),
    ("How many riders do we have?", "combination"), ("How many customers are new?", '"new"'), ("How many orders in October?", '"october"')]:
    query, reason = ask.match(question)
    check(f"Chat points elsewhere or declines: {question}", query is None and says in reason, f" ({query.title if query else reason})")

# Every measure split by city, store, week and day of the week, against the main tables.
AMOUNTS = {"orders": "count(*)", "customers": "count(DISTINCT o.customer_id)", "sales": "sum(o.gmv)", "basket": "sum(o.gmv) / count(*)", "margin": "sum(m.margin) / count(*)",
           "ontime": "100.0 * count(*) FILTER (WHERE o.delivered_minutes <= o.promised_minutes) / count(*)", "minutes": "sum(o.delivered_minutes) / count(*)", "refunds": "100.0 * sum(m.refund_amount) / sum(o.gmv)"}
GROUPS = {"city": "o.city", "store": "o.store_id", "week": "date_trunc('week', o.order_date)::DATE", "weekday": "dayname(o.order_date)"}
splits = [q for q in ask.QUERIES if q.title.endswith(", night and day") and len(q.needs) == 2 and q.needs & set(AMOUNTS) and q.needs & set(GROUPS)]
wrong = []
for query in splits:
    measure, group = (query.needs & set(AMOUNTS)).pop(), (query.needs & set(GROUPS)).pop()
    table = ask.run_select(app, query.sql)
    for part, hours in (("night", NIGHT), ("day", DAY)):
        direct = {str(k)[:10]: float(v) for k, v in full.execute(f"SELECT {GROUPS[group]}, {AMOUNTS[measure]} {MAIN} AND {hours} GROUP BY 1").fetchall()}
        ours = {str(k)[:10]: float(v) for k, v in zip(table.iloc[:, 0], table[next(c for c in table.columns if c.startswith(part + "_"))]) if v == v and v is not None}
        ours = {k: v for k, v in ours.items() if v or k in direct}  # a store that is closed at night has 0 night orders
        if ours.keys() != direct.keys() or any(abs(ours[k] - direct[k]) > 0.0051 for k in ours):
            wrong.append(f"{query.title}, {part}")
check("Every split of every measure matches the main tables", len(splits) >= 25 and not wrong, f" ({len(splits)} queries){''.join(chr(10) + '      ' + w for w in wrong)}")
chat = ask.locked_copy()
check("Every chat query runs on the locked copy", all(len(ask.run_select(chat, query.sql)) for query in ask.QUERIES), f" ({len(ask.QUERIES)} queries)")

# 3. The locked copy must refuse anything except one SELECT on its own tables.
locked = ask.locked_copy()
orders_file = (ROOT / "app" / "data" / "orders.parquet").as_posix()
for name, sql in {
    "deleting data": "DELETE FROM orders",
    "two statements": "SELECT 1; DROP TABLE orders",
    "reading a file": f"SELECT * FROM read_parquet('{orders_file}')",
    "writing a file": "COPY orders TO 'stolen.csv'",
    "changing settings": "SET enable_external_access = true",
}.items():
    try:
        ask.run_select(locked, sql)
        check(f"Chat refuses {name}", False)
    except (ValueError, duckdb.Error):
        check(f"Chat refuses {name}", True)
check("Chat limits rows", len(ask.run_select(locked, "SELECT * FROM orders")) == ask.ROW_LIMIT)
slow = "SELECT sum(a.gmv * b.gmv * c.gmv) FROM orders a, orders b, orders c"
try:
    ask.run_select(locked, slow)
    check("Chat stops slow queries", False)
except duckdb.Error:
    check("Chat stops slow queries", True)

# 4. The page itself: loads, reacts to a filter and answers a question without an error.
from streamlit.testing.v1 import AppTest

page = AppTest.from_file(str(ROOT / "app" / "streamlit_app.py"), default_timeout=60).run()


def shows(text):
    return any(text in block.value for block in page.markdown)


check("Page loads", not page.exception and shows("173,726"))
strip = next(block.value for block in page.markdown if 'class="hours read"' in block.value)
check("Hour strip shows the exact margin and orders for every hour", all(
    f">{rupees(margin, 2)}</b> per order" in strip and f"<b>{orders:,}</b> orders" in strip for margin, orders in metrics.by_hour(app).values()))
decision = json.loads((ROOT / "app" / "data" / "results.json").read_text(encoding="utf-8"))["decision"]
for city, need in decision["break_even"].items():
    money = decision["cities"]["Official"][city]
    card = next(block.value for block in page.markdown if 'class="cities"' in block.value).split(f"<span>{city}</span>")[1].split('class="city"')[0]
    wanted = [f"{need['expected']:.1f} <", f"needs {need['needed']:.1f}<"] + [rupees(money[k]) for k in ("as_is", "pays", "low", "high")]
    check(f"City card matches the report: {city}", all(text in card for text in wanted))
check("City title names the cities with enough orders", shows("only Bengaluru gets enough"))
ours, today = decision["options"]["Official"]["C"], decision["options"]["Official"]["A"][0]
check("Our plan's tile matches the report", all(shows(text) for text in (f'huge">{rupees(ours[0] / 1e5, 2)} lakh', f"{rupees(ours[1] / 1e5, 2)} to {rupees(ours[2] / 1e5, 2)} lakh", f"<b>{rupees(-today / 1e5, 2)} lakh</b>")))
weeks = json.loads((ROOT / "app" / "data" / "results.json").read_text(encoding="utf-8"))["experiment"]["weekly"]
forecast = json.loads((ROOT / "app" / "data" / "results.json").read_text(encoding="utf-8"))["forecast"]
check("Forecast tile shows 3,538 orders and the published range", all(shows(f"<b>Week {w}</b><span>about <b>{sum(c[str(w)] for c in forecast['forecast'].values()):,}</b></span><span>{forecast['range']['All cities'][0]:,} to {forecast['range']['All cities'][1]:,}</span>") for w in range(9, 13)) and shows("3,330 to 3,680"))
check("The first page links to the report, the memo and the code", all(shows(text) for text in ("docs.google.com/document/d/1IZf2_6v8RdqMBTtSGzV9Y94vkxJa1yQ5_ntfJvSyTKg/", 'zippto-night-owl" target', "docs/ai_log.md"))
      and "1IZf2_6v8RdqMBTtSGzV9Y94vkxJa1yQ5_ntfJvSyTKg" in (ROOT / "README.md").read_text(encoding="utf-8"))
check("Lift tile shows every week", all(shows(f"<b>Week {w['week']}</b><b>{abs(w['lift']) if abs(w['lift']) < 0.05 else w['lift']:.1f}%</b>") for w in weeks))
for question in ask.EXAMPLES:
    next(button for button in page.button if button.label == question).click().run()
    check(f"Example question is answered when pressed: {question}", not page.exception and any(ask.match(question)[0].title == block.value for block in page.subheader))


def chart(kind):
    """One chart on Explore, as a list of its steps. Steps the filters leave out are skipped."""
    block = next(block.value for block in page.markdown if f'class="glide {kind}' in block.value)
    return [step for step in re.split(r'(?=<div class="step)', block)[1:] if not step.startswith('<div class="step folded')]


def charts_match(where):
    """The number in every chart on Explore against the main tables."""
    joined = f"FROM orders o JOIN order_margin m USING (order_id) JOIN experiment e ON e.customer_id = o.customer_id WHERE {where}"
    bands = full.execute(f"""SELECT CASE WHEN o.order_hour < 4 THEN 0 WHEN o.order_hour < 12 THEN 2 WHEN o.order_hour < 17 THEN 3 WHEN o.order_hour < 22 THEN 4 ELSE 5 END AS band,
                             sum(m.margin) / count(*), count(*) {joined} GROUP BY 1 ORDER BY 1""").fetchall()
    steps = [step for step in chart("bands") if "no orders" not in step]
    good = len(steps) == len(bands) and all(f">{rupees(margin, 2)}</b> per order" in step and f"<b>{count:,}</b> orders" in step for step, (_, margin, count) in zip(steps, bands))
    weeks = full.execute(f"""SELECT date_trunc('week', o.order_date) AS week, count(*) FILTER (WHERE o.order_hour < 4), count(*) FILTER (WHERE o.order_hour >= 4) {joined}
                             GROUP BY 1 ORDER BY 1""").fetchall()
    good = good and len(chart("weeks")) == len(weeks) and all(f"Night <b>{night:,}</b>" in step and f"Day <b>{day:,}</b>" in step for step, (_, night, day) in zip(chart("weeks"), weeks))
    nights = full.execute(f"SELECT o.order_date, sum(m.margin), count(*) {joined} AND o.order_hour < 4 GROUP BY 1 ORDER BY 1").fetchall()
    good = good and len(chart("dates")) == len(nights) and all(f">{rupees(total)}</b>" in step and f"<b>{count:,}</b> orders" in step for step, (_, total, count) in zip(chart("dates"), nights))
    money = full.execute(f"SELECT avg(m.net_revenue), avg(m.rider_cost), avg(m.packaging), avg(m.store_cost), avg(m.margin) {joined} AND o.order_hour < 4").fetchone()
    good = good and all(f">{rupees(value if i in (0, 4) else abs(value), 2)}</b> per order" in step for i, (step, value) in enumerate(zip(chart("bridge"), money, strict=True)))
    # A bar is as long as its number: the longest night fills the chart from the zero line, and the others are in proportion.
    sizes = [100 - sum(float(n) for n in re.search(r"top:(-?[0-9.]+)%;bottom:(-?[0-9.]+)%", step).groups()) for step in chart("dates")]
    span = max(0, *(total for _, total, _ in nights)) - min(0, *(total for _, total, _ in nights))
    return good and all(abs(size - 100 * abs(total) / span) < 0.02 for size, (_, total, _) in zip(sizes, nights))


def cards_match(where):
    """The detail behind the six number cards against the main tables. Returns what is wrong, so nothing means all is well."""
    block = next(block.value for block in page.markdown if 'class="cards three"' in block.value)
    shown = {name: numbers for name, *numbers in re.findall(r'<div class="row[^>]*><span>([^<]+)</span><span[^>]*>([^<]*)</span><span[^>]*>([^<]*)</span>', block)}
    wanted, total = {}, full.execute(f"SELECT count(*) FROM orders o JOIN experiment e ON e.customer_id = o.customer_id WHERE {where}").fetchone()[0]
    for i, hours in enumerate(("o.order_hour < 4", "o.order_hour >= 4")):
        o = full.execute(f"""
            SELECT count(*), count(DISTINCT o.customer_id), sum(o.gmv), sum(m.net_revenue), sum(m.refund_amount), median(o.gmv), quantile_cont(o.gmv, 0.9), sum(m.rider_cost) + sum(m.packaging),
                   sum(m.store_cost), sum(m.margin), sum(o.delivered_minutes), count(*) FILTER (WHERE o.delivered_minutes > o.promised_minutes),
                   sum(o.delivered_minutes - o.promised_minutes) FILTER (WHERE o.delivered_minutes > o.promised_minutes), max(o.promised_minutes)
            FROM orders o JOIN order_margin m USING (order_id) JOIN experiment e ON e.customer_id = o.customer_id WHERE {where} AND {hours}""").fetchone()
        n, people, sales, kept, refunds, middle, big, delivery, store, margin, minutes, late, late_by, promise = (float(v) for v in o)
        once, five = full.execute(f"""SELECT count(*) FILTER (WHERE n = 1), count(*) FILTER (WHERE n > 4) FROM (SELECT count(*) AS n FROM orders o
                                      JOIN experiment e ON e.customer_id = o.customer_id WHERE {where} AND {hours} GROUP BY o.customer_id)""").fetchone()
        money = lambda v: f"\u20b9{v / 1e7:,.2f} crore" if v >= 1e7 else f"\u20b9{v / 1e5:,.2f} lakh"
        for name, text in {
            "Orders": f"{n:,.0f}", "Customers": f"{people:,.0f}", "Orders per customer": f"{n / people:.1f}", "Share of all orders": f"{100 * n / total:.1f}%",
            "Sales": money(sales), "Zippto keeps": rupees(kept / n, 2), "Share it keeps": f"{100 * kept / sales:.1f}%", "Refunded": f"{100 * refunds / sales:.1f}%",
            "Average order": rupees(sales / n, 2), "Middle order": rupees(middle, 2), "1 in 10 is over": rupees(big, 2),
            "Rider and packaging": rupees(-delivery / n, 2), "Night store": rupees(-store / n, 2) if store else "\u2013", "Left over": rupees(margin / n, 2),
            "Came back": f"{100 * (people - once) / people:.2f}%", "Ordered once": f"{100 * once / people:.2f}%", "5 times or more": f"{100 * five / people:.2f}%",
            "On time": f"{100 * (n - late) / n:.2f}%", "Promise": f"{promise:.0f} min", "Average time": f"{minutes / n:.1f} min", "When late, late by": f"{late_by / late:.1f} min"}.items():
            wanted.setdefault(name, []).append(text)
        if f"<span>{money(kept)}</span>" not in block:  # "Zippto keeps" is on two cards, so its total is looked up by itself
            wanted.setdefault("Zippto keeps, in total", []).append(money(kept))
    # The two bars on a card: as tall as their numbers, from zero, on one scale. The two shares are measured against 100%.
    pairs = [[100 - float(top) - float(bottom) for top, bottom in re.findall(r"<i style=.top:(-?[0-9.]+)%;bottom:(-?[0-9.]+)%", card)] for card in block.split('class="pair"')[1:]]
    amounts = [[float(re.sub(r"[^0-9.]", "", text)) * (1e7 if "crore" in text else 1e5 if "lakh" in text else 1) for text in wanted[name]]
               for name in ("Orders", "Sales", "Average order", "Left over", "Came back", "On time")]
    for name, sizes, (night, day), whole in zip(("Orders", "Sales", "AOV", "Margin", "Repeat rate", "On time"), pairs, amounts, (0, 0, 0, 1, 100, 100), strict=True):
        tallest = whole if whole > 1 else night + day if whole else max(night, day)  # a loss hangs below the line, so both lengths share the height
        if any(abs(size - 100 * amount / tallest) > 0.1 for size, amount in zip(sizes, (night, day), strict=True)):
            wanted.setdefault(f"Bars for {name}", []).append(f"{sizes}")
    return [f"{name}: {shown.get(name)} should be {numbers}" for name, numbers in wanted.items() if shown.get(name) != numbers]


check("Explore's charts match the main tables", charts_match("TRUE"))
wrong = cards_match("o.since_launch")
check("The detail behind every number card matches the main tables", not wrong, "".join(f"\n      {line}" for line in wrong))


def drilled(title, rows):
    return not page.exception and shows(f'aria-level="3">{title}</div>') and len(page.dataframe[0].value) == rows


def nights_lost(store):
    lost, count = full.execute("SELECT count(*) FILTER (WHERE total < 0), count(*) FROM (SELECT sum(m.margin) AS total FROM orders o JOIN order_margin m USING (order_id) "
                               "WHERE o.store_id = ? AND o.order_hour < 4 GROUP BY o.order_date)", [store]).fetchone()
    return f"{store} lost money on {lost} of {count} nights"


check("Drill-down starts with the four cities", drilled("All stores together lost money on 56 of 56 nights", 4))
page.selectbox(key="drill_city").select("Hyderabad").run()
check("Drill-down opens a city's stores", drilled("Hyderabad lost money on 56 of 56 nights", 7))
page.selectbox(key="drill_store").select("SHYD02").run()
check("Drill-down opens a store's nights", drilled("SHYD02 lost money on 55 of 56 nights", 56))
page.selectbox(key="drill_store").select("SHYD03").run()
check("Drill-down switches from one store to another", page.selectbox(key="drill_store").value == "SHYD03" and drilled(nights_lost("SHYD03"), 56))
page.selectbox(key="drill_city").select("Bengaluru").run()
check("Drill-down switches from a store to another city", page.selectbox(key="drill_store").value == "All stores" and drilled("Bengaluru lost money on 36 of 56 nights", 7))
page.selectbox(key="drill_city").select("All cities").run()
page.selectbox(key="drill_store").select("SGUR00").run()
check("A store can be chosen without its city", page.selectbox(key="drill_city").value == "Gurugram" and drilled("SGUR00 lost money on 56 of 56 nights", 56))
page.selectbox(key="drill_city").select("Hyderabad").run()
page.selectbox(key="drill_store").select("SHYD02").run()
page.selectbox(key="drill_store").select("All stores").run()
check("Drill-down goes back to the city", drilled("Hyderabad lost money on 56 of 56 nights", 7))
page.selectbox(key="drill_store").select("SHYD04").run()
check("A store that is closed at night shows its days", drilled("SHYD04 made money on 56 of 56 days", 56))
page.multiselect(key="city").select("Mumbai").run()
check("Drill-down steps back when a filter leaves the city out", not page.exception and list(page.dataframe[0].value["place"]) == ["Mumbai"])
check("Page reacts to the city filter", not page.exception and shows("53,326"))
check("Explore's charts follow the city filter", charts_match("o.city = 'Mumbai'"))
wrong = cards_match("o.since_launch AND o.city = 'Mumbai'")
check("The detail behind the number cards follows the city filter", not wrong, "".join(f"\n      {line}" for line in wrong))
page.multiselect(key="band").set_value(["04-06"]).run()
check("Filters with no orders say so and keep the page in place", not page.exception and shows("No orders match these filters. Remove one, or press Clear.") and len(chart("bands")) == 1 and len(chart("weeks")) == 8)
page.multiselect(key="band").set_value([]).run()
page.text_input(key="question").set_value("How many orders came from Delhi?").run()
check("Page declines a question it can't answer", not page.exception and any("can't answer" in box.value for box in page.info))
page.button_group(key="refund_cost").set_value("All of it").run()
check("Refund choice changes the answer", not page.exception and shows('<div class="on">On these costs, every version'))
check("Refund choice shows the change from the cost sheet", shows('<div class="on">Zippto pays the customer back in full') and shows("That takes \u20b92.42 lakh off our plan") and shows("\u20b92.42</span> lakh worse"))
page.button_group(key="refund_cost").set_value("Nothing").run()
page.button_group(key="discount_cost").set_value("All of it").run()
check("Discount choice changes the answer", not page.exception and shows('<div class="on">On these costs, even Bengaluru alone only about breaks even'))
check("Discount choice shows the change from the cost sheet", shows('<div class="on">Zippto pays for the whole discount') and shows("That takes \u20b91.50 lakh off our plan") and shows("\u20b91.50</span> lakh worse"))
page.button(key="clear").click().run()
check("Clear button removes the filters", not page.exception and shows("173,726") and not page.multiselect(key="city").value)
check("Clear button closes the drill-down", drilled("All stores together lost money on 56 of 56 nights", 4))

# 5. The Experiment page. Unchanged, it is the published experiment. Changed, it is the same people counted again.
def close(a, b, by=1e-6):
    return abs(float(a) - float(b)) <= by


ours = versions.count(app)
published = [("nights", "frequency"), ("money", "margin"), ("tried", "conversion"), ("days", "day_orders")]
check("Unchanged, the experiment is the published one", all(
    close(ours[a]["free"], report[b]["free"]) and close(ours[a]["paid"], report[b]["control"]) and close(ours[a]["diff"], report[b]["diff"])
    and close(ours[a]["diff_low"], report[b]["low"], 1e-3) and close(ours[a]["diff_high"], report[b]["high"], 1e-3) for a, b in published)
    and all(close(ours[a][x], report[b][y]) for a, b in (("nights", "lift"), ("tried", "buyers_lift")) for x, y in (("lift", "lift"), ("low", "low"), ("high", "high")))
    and all(close(a[k], b[k]) for a, b in zip(ours["weekly"], report["weekly"], strict=True) for k in ("lift", "low", "high")))
segments = {s["name"]: s for s in report["segments"]}
check("Each city and each kind of customer matches the report", all(
    close(v["nights"][k], s[k]) and close(v["money"]["diff"], s["margin"]) and v["people"] == s["people"]
    for v, s in [(versions.count(app, city=c), segments[c]) for c in versions.CITIES[1:]]
    + [(versions.count(app, customers=c), s) for c, s in zip(list(versions.CUSTOMERS)[1:], [segments[n] for n in ("0 orders before launch", "1-2 orders before", "3-5 orders before", "6 or more before")])]
    for k in ("lift", "low", "high")))

GROUPS_BEFORE = {"all customers": "TRUE", "0 orders before launch": "u.pre_orders = 0", "1-2 orders before launch": "u.pre_orders IN (1, 2)",
                 "3-5 orders before launch": "u.pre_orders IN (3, 4, 5)", "6+ orders before launch": "u.pre_orders > 5"}
wrong = []
MIXES = [("weeks 1 to 4", "all cities", "all customers", "half"), ("weeks 5 to 8", "all cities", "all customers", "half"), ("week 1 only", "Bengaluru", "all customers", "half"),
         ("week 8 only", "all cities", "6+ orders before launch", "half"), ("weeks 1 to 2", "Gurugram", "0 orders before launch", "half"), ("weeks 3 to 8", "Hyderabad", "all customers", "half"),
         ("weeks 1 to 7", "Mumbai", "3-5 orders before launch", "half"), ("weeks 2 to 8", "all cities", "1-2 orders before launch", "half"), ("weeks 7 to 8", "Hyderabad", "0 orders before launch", "half"),
         ("all 8 weeks", "Mumbai", "6+ orders before launch", "half"), ("all 8 weeks", "all cities", "all customers", "10%"), ("weeks 1 to 4", "Mumbai", "all customers", "80%")]
for mix in MIXES:
    weeks, city, customers, share = mix
    (start, end), version = versions.WEEKS[weeks], versions.count(app, *mix)
    rows = full.execute(f"""
        WITH people AS (SELECT customer_id, experiment_group FROM experiment_users u WHERE {GROUPS_BEFORE[customers]} AND {"TRUE" if city == "all cities" else f"u.city = '{city}'"}),
        nights AS (SELECT customer_id, sum(night_orders) AS nights FROM experiment_weeks WHERE week BETWEEN {start} AND {end} GROUP BY customer_id),
        other AS (SELECT customer_id, sum(margin + store_cost) FILTER (WHERE is_night) AS money, count(*) FILTER (WHERE NOT is_night) AS days FROM order_margin
                  WHERE order_date BETWEEN DATE '2026-09-28' + {7 * (start - 1)} AND DATE '2026-09-28' + {7 * end - 1} GROUP BY customer_id)
        SELECT experiment_group, count(*), avg(nights)::DOUBLE, var_samp(nights)::DOUBLE, avg(coalesce(money, 0))::DOUBLE, var_samp(coalesce(money, 0)::DOUBLE), avg((nights > 0)::INT)::DOUBLE, avg(coalesce(days, 0))::DOUBLE
        FROM people JOIN nights USING (customer_id) LEFT JOIN other USING (customer_id) GROUP BY 1""").fetchall()
    side = {group: values for group, *values in rows}
    free, paid = side["free_delivery"], side["control"]
    size = free[0] + paid[0]
    part = {"half": free[0] / size, "10%": 0.1, "80%": 0.8}[share]
    error = 1.96 * (free[4] / (size * part) + paid[4] / (size * (1 - part))) ** 0.5
    if not (version["people"] == size and close(version["nights"]["lift"], 100 * (free[1] / paid[1] - 1)) and close(version["tried"]["free"], free[5]) and close(version["tried"]["paid"], paid[5])
            and close(version["days"]["free"], free[6]) and close(version["days"]["paid"], paid[6]) and close(version["money"]["diff"], free[3] - paid[3], 1e-4)
            and close(version["money"]["diff_low"], free[3] - paid[3] - error, 1e-3) and close(version["given_up"], (paid[3] - free[3]) * size * part, 1)):
        wrong.append(" | ".join(mix))
check(f"Changed, {len(MIXES)} versions match the main tables", not wrong, "".join(f"\n      {w}" for w in wrong))
every = [(w, c, k, s) for w in list(versions.WEEKS)[::3] for c in versions.CITIES[::2] for k in list(versions.CUSTOMERS)[::2] for s in ("half", "20%")]
texts = [versions.page(versions.count(app, *choice), ours, choice) for choice in every]
check("Every kind of version can be drawn, with a short title", not any("nan" in t or "None" in t for t in texts) and all(len(re.search(r'aria-level="3">([^<]+)<', t).group(1)) <= 110 for t in texts), f" ({len(every)} versions)")


def experiment_shows(*wanted):
    block = next((block.value for block in page.markdown if '<div class="exp' in block.value and "exp-tile" in block.value), "")
    return not page.exception and all(text in block for text in wanted)


check("The Experiment page opens with our experiment", experiment_shows("+14.9%</span>", "but only at first.", "What free delivery changed", "+10.1 to +19.8%", "\u20b92.63 lakh", ">Unclear<"))
page.selectbox(key="exp_weeks").select("weeks 1 to 4").run()
check("A change is compared with our experiment", experiment_shows("If we had stopped after week 4, free delivery would have looked better than it was.", "+22.4%</span>", "original +14.9%", "Is the answer the same?", ">Different<", "\u20b91.10 lakh", "\u20b92.63 lakh"))
page.selectbox(key="exp_share").select("10%").run()
check("A changed share is marked as worked out, not observed", shows("The share is worked out from the same people, not observed."))
page.button(key="exp_reset").click().run()
check("Back to the original brings our experiment back", experiment_shows("but only at first.", "What free delivery changed") and page.selectbox(key="exp_weeks").value == "all 8 weeks" and page.selectbox(key="exp_share").value == "half")
print(f"\nFinished: {ran - failed} of {ran} passed")
sys.exit(1 if failed else 0)
