"""Check the margin tables. Run analysis/margin.py first."""
import sys
from pathlib import Path

import duckdb

con = duckdb.connect(str(Path(__file__).parents[1] / "data" / "zippto.duckdb"), read_only=True)

# Each query gives a gap that should be zero (allowing for tiny rounding).
RULES = {
    "City margins add up to the total": """
        SELECT (SELECT sum(margin) FROM order_margin)
             - (SELECT sum(m) FROM (SELECT sum(margin) AS m FROM order_margin GROUP BY city))""",
    "City x hour band cells add up to the total": """
        SELECT (SELECT sum(margin) FROM order_margin)
             - (SELECT sum(m) FROM
                (SELECT count(*) * avg(margin) AS m FROM order_margin GROUP BY city, hour_band))""",
    "Every order since launch has a margin": """
        SELECT (SELECT count(*) FROM orders WHERE since_launch)
             - (SELECT count(margin) FROM order_margin)""",
    "Night store cost is 16 stores x 56 nights x Rs 2,300": """
        SELECT 16 * 56 * 2300 - (SELECT sum(store_cost) FROM store_nights)""",
    "Store cost shared to orders, plus empty nights, is the full bill": """
        SELECT (SELECT sum(store_cost) FROM store_nights)
             - (SELECT sum(store_cost) FROM order_margin)
             - (SELECT coalesce(sum(store_cost), 0) FROM empty_store_nights)""",
    "Day orders carry no night store cost": """
        SELECT sum(store_cost) FROM order_margin WHERE NOT is_night""",
    "Every refund since launch is attached to one order": """
        SELECT (SELECT sum(refund_amount) FROM refunds WHERE since_launch)
             - (SELECT sum(refund_amount) FROM order_margin)""",
}

failed = 0
for rule, sql in RULES.items():
    gap = float(con.execute(sql).fetchone()[0])
    ok = abs(gap) < 0.01
    failed += not ok
    print(f"{'PASS' if ok else 'FAIL'}  {rule}" + ("" if ok else f" (gap {gap:,.2f})"))
sys.exit(1 if failed else 0)
