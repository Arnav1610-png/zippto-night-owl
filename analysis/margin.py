"""Build the margin tables and write docs/unit_economics.md. Run analysis/clean.py first."""
import os
from pathlib import Path

import duckdb

ROOT = Path(__file__).parents[1]
os.chdir(ROOT)  # the SQL files use paths that start at the project folder

BANDS = ["00-04", "04-06", "06-12", "12-17", "17-22", "22-24"]


def table(headers, rows):
    """A Markdown table: first column on the left, numbers on the right."""
    lines = ["| " + " | ".join(headers) + " |", "|---|" + "---:|" * (len(headers) - 1)]
    lines += ["| " + " | ".join(str(cell) for cell in row) + " |" for row in rows]
    return lines + [""]


def money(value):
    return f"{value:,.2f}"


def main():
    con = duckdb.connect("data/zippto.duckdb")
    con.execute(Path("sql/02_margin.sql").read_text(encoding="utf-8"))

    def rows(sql):
        return con.execute(sql).fetchall()

    # 1. From sales value to margin, per order.
    night, day = (
        rows(f"""
            SELECT avg(gmv), avg(discount), avg(delivery_fee), avg(net_revenue), avg(rider_cost),
                   avg(packaging), avg(store_cost), avg(margin), count(*)
            FROM order_margin WHERE is_night = {is_night}""")[0]
        for is_night in (True, False)
    )
    labels = ["GMV", "Discount", "Delivery fee", "Net revenue", "Rider", "Packaging",
              "Night store", "**Margin**", "Orders"]
    build_up = [
        (label, f"{n:,}", f"{d:,}") if label == "Orders" else (label, money(n), money(d))
        for label, n, d in zip(labels, night, day)
    ]

    # 2. City by hour band.
    cells = {
        (city, band): (margin, orders)
        for city, band, margin, orders in rows(
            "SELECT city, hour_band, avg(margin), count(*) FROM order_margin GROUP BY ALL")
    }
    cities = [c for (c,) in rows(
        "SELECT city FROM order_margin WHERE is_night GROUP BY city ORDER BY avg(margin)")]
    by_band = [
        [city] + [f"{money(cells[city, b][0])} ({cells[city, b][1]:,})" if (city, b) in cells
                  else "no orders" for b in BANDS]
        for city in cities
    ]

    # 3. Break-even: how many orders cover the Rs 2,300 at today's margin before store cost?
    #    Three views of refunds: ignored (official), margin lost, whole value lost.
    views = {
        "Official (refunds ignored)": "0",
        "Refunds cost 22% of their value": "refund_margin_lost",
        "Refunds cost their full value": "refund_amount",
    }
    even, refund_rows = [], []
    for name, refund_cost in views.items():
        result = rows(f"""
            WITH per_city AS (
                SELECT city, count(*) AS orders,
                       sum(margin + store_cost - {refund_cost}) AS before_store
                FROM order_margin WHERE is_night GROUP BY city
            ), nights AS (
                SELECT city, count(*) AS nights, sum(store_cost) AS store_cost
                FROM store_nights GROUP BY city
            )
            SELECT coalesce(city, 'All cities'),
                   sum(orders) / sum(nights),
                   sum(before_store) / sum(orders),
                   sum(store_cost) / sum(nights) / (sum(before_store) / sum(orders)),
                   (sum(before_store) - sum(store_cost)) / sum(orders),
                   sum(before_store) - sum(store_cost)
            FROM per_city JOIN nights USING (city)
            GROUP BY ROLLUP (city)""")
        result.sort(key=lambda r: (r[0] == "All cities", cities.index(r[0]) if r[0] in cities else 0))
        for city, actual, before, needed, margin, total in result:
            need = f"{needed:.1f}" if before > 0 else "never"
            if name.startswith("Official"):
                even.append((city, f"{actual:.1f}", money(before), need,
                             f"{needed - actual:+.1f}", f"{total:,.0f}"))
            refund_rows.append((name, city, money(before), money(margin), need, f"{actual:.1f}"))
    day_views = rows("""SELECT avg(margin), avg(margin - refund_margin_lost),
                        avg(margin - refund_amount) FROM order_margin WHERE NOT is_night""")[0]
    # The cost sheet takes the discount off sales before the 22%, so only 22% of each
    # discount counts as a cost. This shows the margin if Zippto pays all of it.
    full_discount = rows("""
        SELECT avg(margin - (1 - c.margin_rate) * discount)
        FROM order_margin CROSS JOIN costs c GROUP BY is_night ORDER BY is_night DESC""")
    empty = rows("SELECT coalesce(sum(nights), 0) FROM empty_store_nights")[0][0]
    total_nights = rows("SELECT count(*) FROM store_nights")[0][0]

    lines = [
        "# Unit economics since launch", "",
        "Written by `analysis/margin.py`. Do not edit by hand. All money is in rupees.", "",
        "## What one order earns", "",
        *table(["Per order", "Night", "Day"], build_up),
        "Net revenue = 22% x (GMV - discount) + delivery fee. "
        "Margin = net revenue - rider - packaging - night store.", "",
        "## Margin per order by city and hour (orders in brackets)", "",
        *table(["City"] + BANDS, by_band),
        "## Orders each store needs per night to break even", "",
        *table(["City", "Orders per store-night", "Margin before store cost", "Orders needed",
                "Gap", "Total night margin"], even),
        f"Store-nights with no orders: {empty} of {total_nights}.", "",
        "## If refunds are counted as a cost (night orders)", "",
        *table(["View", "City", "Margin before store cost", "Margin per order", "Orders needed",
                "Orders per store-night"], refund_rows),
        f"Day margin per order under the same three views: {money(day_views[0])}, "
        f"{money(day_views[1])} and {money(day_views[2])}.", "",
        "## If Zippto pays the whole discount", "",
        "The cost sheet formula counts only 22% of each discount as a cost. If Zippto funds "
        f"discounts in full, margin per order is {money(full_discount[0][0])} at night and "
        f"{money(full_discount[1][0])} by day.", "",
    ]
    Path("docs/unit_economics.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    con.close()


if __name__ == "__main__":
    main()
