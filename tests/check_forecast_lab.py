"""Check the forecast lab's key numbers a second way: other code, formulas instead of simulation, and sums that must agree.

Run analysis/forecast_lab.py first.
"""
import hashlib
import json
import subprocess
import sys
from math import sqrt
from pathlib import Path

import duckdb
import numpy as np
from scipy import optimize, stats

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "analysis"))
import forecast_lab as lab

con = duckdb.connect(str(ROOT / "data" / "zippto.duckdb"), read_only=True)
data = json.loads((ROOT / "app" / "data" / "forecast_scenarios.json").read_text(encoding="utf-8"))
published = json.loads((ROOT / "app" / "data" / "results.json").read_text(encoding="utf-8"))
page = (ROOT / "docs" / "forecast_lab.md").read_text(encoding="utf-8")
OUTPUTS = [ROOT / "app/data/forecast_scenarios.json", ROOT / "docs/forecast_lab.md", *sorted((ROOT / "docs/images").glob("forecast_lab_*.svg"))]
ran = failed = 0


def check(name, ok, note=""):
    global ran, failed
    ran += 1
    failed += not ok
    print(f"{'PASS' if ok else 'FAIL'}  {name}{note}")


def near(a, b, share=0.0, size=0.0):
    return abs(a - b) <= size + share * abs(b)


# ---------- 1. The weekly numbers and the score, straight from the orders ----------
weekly = {(city, group, week): n for city, group, week, n in con.execute("""
    SELECT m.city, e.experiment_group, date_diff('day', DATE '2026-09-28', m.order_date) // 7 + 1, count(*)
    FROM order_margin m JOIN experiment e USING (customer_id) WHERE m.is_night GROUP BY ALL""").fetchall()}
total = {(city, week): weekly[city, "control", week] + weekly[city, "free_delivery", week] for city in lab.CITIES for week in range(1, 9)}
real, people = lab.load(con)
check("Weekly orders match the orders table", all(real["orders"][0, g, c, w - 1] == weekly[city, group, w] for g, group in enumerate(("control", "free_delivery")) for c, city in enumerate(lab.CITIES) for w in range(1, 9)))


def simple_miss(starts):
    misses = [abs(total[city, start] / total[city, week] - 1) for start in starts for week in range(start + 1, min(start + 4, 8) + 1) for city in lab.CITIES]
    return 100 * sum(misses) / len(misses)


errors, tests = lab.test_methods(real, people)
check("The simple method's miss, worked out with plain loops", near(lab.scores(errors)[lab.SIMPLE][0], simple_miss((3, 4, 5, 6, 7)), size=1e-9), f" ({simple_miss((3, 4, 5, 6, 7)):.2f}%)")
check("From weeks 4 to 7 it is the published 3.1%", near(simple_miss((4, 5, 6, 7)), 3.07, size=0.01))
import forecast
old = forecast.run(con)
check("The four published methods give the published 4-week totals", all(near(lab.METHODS[name](real, people, 4).sum(), old["others"][name], size=0.01) for name in old["others"]))

# ---------- 2. The count model, fitted by an optimiser instead of a grid ----------
counts, free_people, paying_people = real["orders"][0], people[1], people[0]


def unlikely(numbers):
    level, start, keep = np.exp(numbers[:4]), numbers[4], numbers[5]
    lift = 1 + start * keep ** np.arange(8)
    expected = np.stack([np.outer(level * paying_people, np.ones(8)), np.outer(level * free_people, lift)])
    return (expected - counts * np.log(expected)).sum()


best = min((optimize.minimize(unlikely, [*[np.log(0.08)] * 4, 0.3, k], method="L-BFGS-B", bounds=[(None, None)] * 4 + [(0, 1.2), (0.01, 1)]) for k in (0.5, 0.8)), key=lambda r: r.fun)
level, start, keep = np.exp(best.x[:4]), best.x[4], best.x[5]
ours = lab.fitted(real, people)
check("The count model's levels agree with an optimiser", all(near(a, b, share=0.003) for a, b in zip(ours[0], level)))
check("Its fade agrees too", near(ours[1], start, size=0.02) and near(ours[2], keep, size=0.02), f" (starts {100 * start:.0f}%, keeps {keep:.2f})")

# ---------- 3. The ranges, from formulas instead of simulation ----------
simple = {(r["city"], r["week"]): r for r in data["simple_method"]["rows"]}
now, last = simple["All cities", "23-29 Nov"], sum(total[city, 8] for city in lab.CITIES)
# Two weeks of counting luck: the week we copy and the week we predict.
formula = 1.96 * sqrt(2 * last)
check("The simple method still says last week", now["orders"] == last == 3538)
check("The new range is as wide as the formula says", near((now["high"] - now["low"]) / 2, formula, share=0.08), f" (+/-{(now['high'] - now['low']) / 2:.0f} against +/-{formula:.0f})")
half = lab.published_range(real)[1][0]  # the rule behind the range we first published
check("The first range was 3,427 to 3,649", (round(last * (1 - half)), round(last * (1 + half))) == (3427, 3649))
lift_left = [start * keep ** week for week in range(7, 12)]
drift = np.mean([(2 + later) / (2 + lift_left[0]) - 1 for later in lift_left[1:]])  # the last of the free effect still fading
spread = sqrt(2 / (last * (1 + drift)))
hold = 100 * (stats.norm.cdf((half - drift) / spread) - stats.norm.cdf((-half - drift) / spread))
said = float(page.split("It would hold the answer about ")[1].split("%")[0])
check("How often the published range would hold, by formula", near(hold, said, size=3), f" ({hold:.0f}% against {said:.0f}%)")
perfect = 100 * np.mean([sqrt(2 / np.pi) / sqrt(total[city, week]) for city in lab.CITIES for week in range(4, 9)])
said = float(page.split("would miss by about ")[1].split("%")[0])
check("The best possible miss, by formula", near(perfect, said, size=0.1), f" ({perfect:.2f}% against {said:.1f}%)")

# ---------- 4. The scenarios ----------
scenarios = {s["id"]: s for s in data["scenarios"]}
rows = {key: {(r["city"], r["week"]): r for r in s["rows"]} for key, s in scenarios.items()}
everything = [r for s in scenarios.values() for r in s["rows"]] + [r for group in data["plan_if_orders_change"].values() for r in group]
check("All eight scenarios are there, each marked Measured or Assumed", {key[0] for key in scenarios} == set("12345678") and all(s["kind"] in ("Measured", "Assumed") and s["assumption"] for s in scenarios.values()), f" ({len(scenarios)} versions)")
check("Every range holds its own middle", all(r["low"] < r["orders"] < r["high"] and r["margin_low"] < r["margin"] < r["margin_high"] for r in everything))


def adds_up(table, field, allowed):
    cities, weeks = ({k[i] for k in table} - {("All cities", "All 4 weeks")[i]} for i in (0, 1))
    good = all(near(sum(table[c, w][field] for w in weeks), table[c, "All 4 weeks"][field], size=allowed) for c in {k[0] for k in table})
    return good and (len(cities) == 1 or all(near(sum(table[c, w][field] for c in cities), table["All cities", w][field], size=allowed) for w in {k[1] for k in table}))


check("Cities and weeks add up to the totals, in every scenario", all(adds_up(table, "orders", 0.5) and adds_up(table, "margin", 5) for table in rows.values()) and adds_up(simple, "orders", 0.5))
nights = lambda r, key: 28 * (4 if r["week"] == "All 4 weeks" else 1) * (1 if r["city"] != "All cities" else 2 if key == "3" else 4)
check("Orders per store each night, and the number needed, follow from orders and margin", all(
    near(r["per_store_night"], r["orders"] / nights(r, key), size=0.02) and near(r["needed"], 2300 * r["orders"] / (r["margin"] + 2300 * nights(r, key)), size=0.03) for key, s in scenarios.items() for r in s["rows"]))

# Money by hand: people x orders each x what an order earns, minus the stores.
earns = {(city, group): value for city, group, value in con.execute("""
    SELECT u.city, u.experiment_group, sum(u.night_margin) / sum(u.night_orders) FROM experiment_users u GROUP BY ALL""").fetchall()}
everyone = people.sum(0)
by_hand = {city: 4 * level[c] * everyone[c] * earns[city, "control"] - 112 * 2300 for c, city in enumerate(lab.CITIES)}
check("Everyone pays: each city's margin, by hand", all(near(rows["2"][city, "All 4 weeks"]["margin"], value, size=900) for city, value in by_hand.items()))
free_now = [1 + start * keep ** week for week in range(8, 12)]
by_hand = sum(level[c] * (paying_people[c] * 4 * earns[city, "control"] + free_people[c] * sum(free_now) * earns[city, "free_delivery"]) - 112 * 2300 for c, city in enumerate(lab.CITIES))
check("Nothing changes: the margin, by hand", near(rows["1"]["All cities", "All 4 weeks"]["margin"], by_hand, size=2500), f" ({by_hand:,.0f})")
lift = sum(weekly[c, "free_delivery", w] for c in lab.CITIES for w in range(1, 9)) / free_people.sum() / (sum(weekly[c, "control", w] for c in lab.CITIES for w in range(1, 9)) / paying_people.sum()) - 1
by_hand = sum(level[c] * (paying_people[c] + free_people[c] * (1 + lift)) for c in range(4))
check("The lift comes back: it is the published lift, and orders agree by hand", near(100 * lift, published["experiment"]["lift"]["lift"], size=1e-6) and near(rows["6"]["All cities", "7-13 Dec"]["orders"], by_hand, size=10))
check("Orders +10% is 1.1 times nothing changes", all(near(rows["7 (+10%)"][spot]["orders"], 1.1 * r["orders"], size=0.2) for spot, r in rows["1"].items()))
check("Offer ends and that half orders like the rest: the same orders as everyone pays", all(near(rows["5a"][spot]["orders"], r["orders"], size=0.01) for spot, r in rows["2"].items()))
half_result = {option: values[0] / 2 for option, values in published["decision"]["options"]["Official"].items()}  # the published result covers 8 weeks
check("Our plan and everyone pays agree with half of the published 8-week result", near(rows["3"]["All cities", "All 4 weeks"]["margin"], half_result["C"], size=5000) and near(rows["2"]["All cities", "All 4 weeks"]["margin"], half_result["B"], size=5000),
      f" ({rows['3']['All cities', 'All 4 weeks']['margin']:,.0f} against {half_result['C']:,.0f})")
check("The page shows our plan and leaves the other scenarios in the data file", "## The best scenario: our plan" in page and not any(s["name"] in page for key, s in scenarios.items() if key not in ("3", "8")))
check("Only our plan makes money", [key for key, table in rows.items() if key != "8" and table["All cities", "All 4 weeks"]["margin"] > 0] == ["3"] and rows["3"]["All cities", "All 4 weeks"]["margin_low"] > 0)

# ---------- 5. The trial and the tipping points ----------
trial, need = data["trial"], published["decision"]["break_even"]["Mumbai"]
check("The trial uses the published number needed", near(trial["needed"], need["needed"], size=0.001) and near(trial["published_chance"], need["trial_chance"], size=0.001), f" ({trial['needed']:.1f})")
chance = stats.norm.sf((trial["needed"] - trial["expected"]) / ((trial["high"] - trial["low"]) / 3.92))
check("Mumbai's chance, from a bell curve", near(chance, trial["chance"], size=0.04), f" ({100 * chance:.0f}% against {100 * trial['chance']:.0f}%)")
for city, c in (("Bengaluru", 0), ("Mumbai", 1)):
    fall = 1 - 2300 / earns[city, "control"] / (level[c] * everyone[c] / 28)
    check(f"How far {city}'s orders can fall, by hand", near(fall, data["fall_before_a_loss"][city]["fall"], size=0.004), f" ({100 * fall:.1f}%)")

# ---------- 6. Every published place shows the forecast of 3,538 with the new range ----------
ranges = {place: tuple(values) for place, values in published["forecast"]["range"].items()}
check("The published range is 3,330 to 3,680, and comes from the lab", ranges["All cities"] == (3330, 3680) and ranges == lab.weekly_range(real, people))
check("It covers the exact range of each week, to the nearest 10", all(near(edge, value, size=5) for place, (low, high) in ranges.items() for edge, value in (
    (low, min(r["low"] for (city, week), r in simple.items() if city == place and week != "All 4 weeks")), (high, max(r["high"] for (city, week), r in simple.items() if city == place and week != "All 4 weeks")))))
check("The forecast itself did not change", sum(published["forecast"]["forecast"][city]["9"] for city in lab.CITIES) == 3538 and published["forecast"]["others"][lab.SIMPLE] == 14152)
habit = (ROOT / "docs" / "habit_and_forecast.md").read_text(encoding="utf-8")
check("docs/habit_and_forecast.md shows it for all 4 weeks", habit.count("3,538 (3,330 to 3,680)") == 4 and "3,427" not in habit)
try:
    if not (ROOT / "report" / "report.pdf").exists():
        raise FileNotFoundError
    report = subprocess.run(["pdftotext", "-layout", str(ROOT / "report" / "report.pdf"), "-"], capture_output=True, encoding="utf-8").stdout
    check("The report shows it, and the old one is gone", all(text in report for text in ("3,330 to 3,680", *(f"{low:,} to {high:,}" for low, high in ranges.values()))) and "3,427" not in report and "3,649" not in report)
except FileNotFoundError:
    print("SKIP  The report was not read: run report/build_report.py first, and install pdftotext")

# ---------- 7. Same result every time, and nothing else was touched ----------
before = [hashlib.sha256(file.read_bytes()).hexdigest() for file in OUTPUTS]
subprocess.run([sys.executable, str(ROOT / "analysis" / "forecast_lab.py")], check=True, capture_output=True)
check("Running it again gives exactly the same files", before == [hashlib.sha256(file.read_bytes()).hexdigest() for file in OUTPUTS], f" ({len(OUTPUTS)} files)")
changed = subprocess.run(["git", "diff", "--name-only", "main"], cwd=ROOT, capture_output=True, text=True).stdout.split() + subprocess.run(["git", "ls-files", "--others", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True).stdout.split()
ALLOWED = {"app/data/forecast_scenarios.json", "analysis/forecast.py", "app/bento.py", "app/charts.py", "app/streamlit_app.py", "app/data/results.json", "docs/habit_and_forecast.md", "report/build_report.py", "report/report.pdf", "tests/check_dashboard.py"}
others = [name for name in changed if "forecast_lab" not in name and name not in ALLOWED]
if subprocess.run(["git", "branch", "--show-current"], cwd=ROOT, capture_output=True, text=True).stdout.strip() == "forecast-lab":
    check("Only the forecast lab and the places that show the range have changed", not others, f" ({len(set(changed))} files){' '.join(others)}")
print(f"\nFinished: {ran - failed} of {ran} passed")
sys.exit(1 if failed else 0)
