"""Compare our results with the reference numbers worked out before the build.

Run analysis/experiment.py first. A mismatch needs explaining: the reference could be wrong.
"""
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "analysis"))
import decision
import experiment
import questions

con = duckdb.connect(str(ROOT / "data" / "zippto.duckdb"))
rows = {n: questions.run_question(con, n)[3] for n in range(1, 13)}
exp = experiment.run(con)
dec = decision.run(con)["options"]["Official"]
night_orders = con.execute("SELECT count(*) FROM order_margin WHERE is_night").fetchone()[0]
by_city = {city: float(value) for city, value in rows[7]}

CHECKS = [
    # name, ours, reference, decimal places
    ("Q1 delivered orders", rows[1][0][0], 316981, 0),
    *[(f"Q2 net GMV, {r[1]}", r[2], ref, 2) for r, ref in
      zip(rows[2], [32123771.74, 29164027.49, 17017372.66, 16815852.52])],
    ("Q3 night share %", rows[3][0][0], 16.89, 2),
    ("Q4 night order value", rows[4][0][1], 475.08, 2),
    ("Q4 day order value", rows[4][1][1], 575.30, 2),
    ("Q5 night on-time %", rows[5][0][1], 80.31, 2),
    ("Q5 day on-time %", rows[5][1][1], 66.58, 2),
    ("Q6 night margin", rows[6][0][1], -21.52, 2),
    ("Q6 day margin", rows[6][1][1], 97.17, 2),
    ("Q7 Hyderabad", by_city["Hyderabad"], -52.14, 2),
    ("Q7 Gurugram", by_city["Gurugram"], -50.65, 2),
    ("Q7 Mumbai", by_city["Mumbai"], -9.41, 2),
    ("Q7 Bengaluru", by_city["Bengaluru"], -1.77, 2),
    ("Q8 repeat rate %", rows[8][0][0], 85.72, 2),
    ("Q8 night customers", rows[8][0][1], 8968, 0),
    ("Q9 night refund rate %", rows[9][0][1], 2.72, 2),
    ("Q9 day refund rate %", rows[9][1][1], 1.81, 2),
    ("Q10 repeated rows", rows[10][0][0], 3702, 0),
    ("Q11 UTC rows", rows[11][0][0], 102224, 0),
    ("Q12 free delivery", rows[12][0][0], 0.7467, 4),
    ("Q12 control", rows[12][0][1], 0.6501, 4),
    ("Q12 lift %", rows[12][0][2], 14.85, 2),
    ("Experiment: free buyers %", 100 * exp["conversion"]["free"], 21.53, 2),
    ("Experiment: control buyers %", 100 * exp["conversion"]["control"], 21.18, 2),
    ("Experiment: buyers p", exp["conversion"]["p"], 0.38, 2),
    ("Experiment: margin difference", exp["margin"]["diff"], -12.48, 2),
    ("Experiment: margin low", exp["margin"]["low"], -14.16, 2),
    ("Experiment: margin high", exp["margin"]["high"], -10.80, 2),
    ("Experiment: day orders, free", exp["day_orders"]["free"], 3.454, 3),
    ("Experiment: day orders, control", exp["day_orders"]["control"], 3.421, 3),
    ("Experiment: day orders p", exp["day_orders"]["p"], 0.28, 2),
    *[(f"Experiment: week {w['week']} lift %", w["lift"], ref, 1) for w, ref in
      zip(exp["weekly"], [36.6, 27.2, 12.0, 14.4, 10.2, 12.5, 7.5, 0.0])],
    ("Option A gives the Q6 night margin", dec["A"][0] / night_orders, -21.52, 2),
]

failed = 0
for name, ours, reference, places in CHECKS:
    # Half of the last published digit, plus a hair for computer rounding.
    ok = abs(float(ours) - reference) <= 0.5 * 10 ** -places + 1e-9
    failed += not ok
    print(f"{'PASS' if ok else 'DIFF'}  {name}: {float(ours):,.{places}f} (reference {reference:,.{places}f})")
print(f"\n{len(CHECKS) - failed} of {len(CHECKS)} match")
sys.exit(1 if failed else 0)
