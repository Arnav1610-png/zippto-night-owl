"""Every number on the Explore page. Each one is worked out again for the chosen filters."""
from pathlib import Path

import duckdb

DATA = Path(__file__).parent / "data"
PROMISE = {True: 15, False: 10}  # minutes: the delivery promise at night and by day
BANDS = ["00-04", "04-06", "06-12", "12-17", "17-22", "22-24"]


def connect():
    con = duckdb.connect()
    for name in ("orders", "store_nights", "people"):
        con.execute(f"CREATE TABLE {name} AS SELECT * FROM read_parquet('{(DATA / f'{name}.parquet').as_posix()}')")
    return con


def where(filters):
    """Turn {'city': ['Mumbai']} into SQL. An empty list means no filter on that column."""
    parts, values = ["TRUE"], []
    for column, chosen in filters.items():
        if chosen:
            parts.append(f"list_contains(?, {column})")
            values.append(list(chosen))
    return " AND ".join(parts), values


def calendar(con):
    """The first day in the data, the day nights launched, and the number of days."""
    return con.execute("SELECT min(order_date), min(order_date) FILTER (WHERE since_launch), max(order_date) - min(order_date) + 1 FROM orders").fetchone()


def headline(con, filters):
    """The six metrics. Ratios are totals divided by totals, never averages of averages."""
    condition, values = where(filters)
    row = con.execute(f"""
        WITH chosen AS (SELECT * FROM orders WHERE {condition}),
        customers AS (SELECT customer, count(*) AS n FROM chosen GROUP BY customer)
        SELECT count(*), sum(gmv), avg(gmv), sum(margin) / count(*),
               (SELECT 100.0 * count(*) FILTER (WHERE n >= 2) / count(*) FROM customers),
               100.0 * avg(on_time::INT)
        FROM chosen""", values).fetchone()
    return dict(zip(["orders", "gmv", "aov", "margin", "repeat_rate", "on_time"], row))


def by(con, filters, column):
    condition, values = where(filters)
    return con.execute(f"""
        SELECT {column}, is_night, count(*) AS orders, sum(gmv) AS gmv, avg(gmv) AS aov,
               avg(margin) AS margin, 100.0 * avg(on_time::INT) AS on_time
        FROM orders WHERE {condition}
        GROUP BY {column}, is_night ORDER BY {column}, is_night DESC""", values).df()


def night_parts(con, filters):
    """What an average night order brings in, what each cost takes, and what is left."""
    condition, values = where(filters)
    row = con.execute(f"""
        SELECT avg(net_revenue), -avg(rider_cost), -avg(packaging), -avg(store_cost), avg(margin)
        FROM orders WHERE {condition} AND is_night""", values).fetchone()
    return list(zip(["Net revenue", "Rider", "Packaging", "Night store", "Left over"], row))


def by_hour(con):
    """Margin per order for every hour of the day since launch: the strip at the top of the page."""
    rows = con.execute("""SELECT order_hour, avg(margin), count(*) FROM orders
                          WHERE since_launch GROUP BY order_hour ORDER BY order_hour""").fetchall()
    return {hour: (margin, orders) for hour, margin, orders in rows}


def behind(con, filters, at_night):
    """What is behind the six metrics, for the night or the day orders. Shown when you point at a number card."""
    condition, values = where(filters)
    row = con.execute(f"""
        WITH chosen AS (SELECT * FROM orders WHERE {condition} AND is_night = ?),
        customers AS (SELECT customer, count(*) AS n FROM chosen GROUP BY customer)
        SELECT (SELECT count(*) FROM customers), count(*) / nullif((SELECT count(*) FROM customers), 0),
               sum(net_revenue), 100.0 * sum(net_revenue) / sum(gmv), 100.0 * sum(refund_amount) / sum(gmv),
               median(gmv), quantile_cont(gmv, 0.9),
               avg(net_revenue), -avg(rider_cost + packaging), -avg(store_cost),
               (SELECT 100.0 * count(*) FILTER (WHERE n = 1) / count(*) FROM customers),
               (SELECT 100.0 * count(*) FILTER (WHERE n >= 5) / count(*) FROM customers),
               avg(delivered_minutes), avg(delivered_minutes - ?) FILTER (WHERE NOT on_time)
        FROM chosen""", values + [at_night, PROMISE[at_night]]).fetchone()
    return dict(zip(["customers", "each", "kept", "kept_share", "refunded", "middle", "big", "kept_each", "delivery_cost", "store_cost",
                     "once", "five", "minutes", "late_by"], row))


def places(con, filters, column):
    """The six metrics for every city or every store, plus how its nights do. Worst night margin first, no nights last."""
    condition, values = where(filters)
    return con.execute(f"""
        WITH chosen AS (SELECT * FROM orders WHERE {condition}),
        customers AS (SELECT {column}, customer, count(*) AS n FROM chosen GROUP BY {column}, customer),
        repeats AS (SELECT {column}, 100.0 * count(*) FILTER (WHERE n >= 2) / count(*) AS repeat_rate
                    FROM customers GROUP BY {column})
        SELECT {column} AS place, count(*) AS orders, sum(gmv) AS gmv, avg(gmv) AS aov, avg(margin) AS margin,
               any_value(repeat_rate) AS repeat_rate, 100.0 * avg(on_time::INT) AS on_time,
               avg(margin) FILTER (WHERE is_night) AS night_margin,
               count(*) FILTER (WHERE is_night) / nullif(count(DISTINCT (store_id, order_date)) FILTER (WHERE is_night), 0)
                   AS orders_per_night
        FROM chosen JOIN repeats USING ({column})
        GROUP BY {column} ORDER BY night_margin NULLS LAST, place""", values).df()


def store_cities(con):
    """{store: its city}"""
    return dict(con.execute("SELECT DISTINCT store_id, city FROM orders").fetchall())


def dates(con, filters, at_night=True):
    """Night by night, or day by day. Repeat rate is left out: it needs more than one night."""
    condition, values = where(filters)
    return con.execute(f"""
        SELECT order_date AS date, count(*) AS orders, sum(gmv) AS gmv, avg(gmv) AS aov, avg(margin) AS margin,
               100.0 * avg(on_time::INT) AS on_time, sum(margin) AS total
        FROM orders WHERE {condition} AND is_night = ?
        GROUP BY order_date ORDER BY order_date""", values + [at_night]).df()
