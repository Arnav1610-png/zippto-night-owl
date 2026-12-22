"""Check the clean tables. Run analysis/clean.py first."""
import sys
from pathlib import Path

import duckdb

con = duckdb.connect(str(Path(__file__).parents[1] / "data" / "zippto.duckdb"), read_only=True)

# Each query counts rows that break a rule, so every answer should be 0.
RULES = {
    "Raw rows are all accounted for": """
        SELECT (SELECT count(*) FROM raw_orders)
             - (SELECT count(*) - count(DISTINCT order_id) FROM raw_orders)
             - (SELECT count(*) FROM orders_unique WHERE is_test)
             - (SELECT count(*) FROM orders_unique WHERE NOT is_test AND status = 'CANCELLED')
             - (SELECT count(*) FROM refunds)
             - (SELECT count(*) FROM orders)""",
    "Copies of an order agree on every value we use": """
        SELECT count(*) FROM (
            SELECT order_id
            FROM (SELECT DISTINCT * EXCLUDE (source_system) FROM orders_fixed)
            GROUP BY order_id HAVING count(*) > 1)""",
    "Every order's city matches its store's city": """
        SELECT count(*) FROM orders_unique o LEFT JOIN stores s USING (store_id)
        WHERE o.city IS DISTINCT FROM s.city""",
    "Every refund found its order": """
        SELECT (SELECT count(*) FROM orders_unique WHERE status = 'REFUNDED' AND NOT is_test)
             - (SELECT count(*) FROM refunds)""",
    "No refund is negative or bigger than its order": """
        SELECT count(*) FROM refunds r JOIN orders o USING (order_id)
        WHERE r.refund_amount <= 0 OR r.refund_amount > o.gmv""",
    "No order falls outside 3 August to 22 November": """
        SELECT count(*) FROM orders
        WHERE order_date NOT BETWEEN DATE '2026-08-03' AND DATE '2026-11-22'""",
    "Night orders exist only after launch, at night stores": """
        SELECT count(*) FROM orders JOIN stores USING (store_id)
        WHERE is_night AND NOT (since_launch AND night_enabled)""",
    "Every customer is in the experiment list": """
        SELECT count(*) FROM orders LEFT JOIN experiment e USING (customer_id)
        WHERE e.experiment_group IS NULL""",
}

failed = 0
for rule, sql in RULES.items():
    bad = con.execute(sql).fetchone()[0]
    failed += bad != 0
    print(f"{'PASS' if bad == 0 else 'FAIL'}  {rule}" + (f" ({bad:,})" if bad else ""))
sys.exit(1 if failed else 0)
