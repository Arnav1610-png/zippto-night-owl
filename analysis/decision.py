"""Compare the options for night delivery and write docs/decision.md.

Run analysis/experiment.py first. Every option covers the same 56 nights and the same costs.
"""
import os
from pathlib import Path

import duckdb
import numpy as np

ROOT = Path(__file__).parents[1]
os.chdir(ROOT)

VIEWS = {"": "Official", "_refund_22": "Refunds cost 22%", "_refund_full": "Refunds cost 100%"}


def run(con):
    cities = con.execute(Path("sql/05_decision.sql").read_text(encoding="utf-8")).df().set_index("city")
    out = {"cities": {}, "options": {}}

    for view, name in VIEWS.items():
        # Scale the average control-group person up to everyone in the city, then pay for the stores.
        pays = cities.all_users * cities[f"margin_per_user{view}"] - cities.store_cost
        error = cities.all_users * cities[f"margin_spread{view}"] / np.sqrt(cities.control_users)
        keep_as_is = cities[f"actual_margin{view}"] - cities.store_cost
        keep = [c for c in cities.index if pays[c] > 0]

        def total(names):
            middle = pays[names].sum()
            spread = 1.96 * np.sqrt((error[names] ** 2).sum())
            return middle, middle - spread, middle + spread

        out["cities"][name] = {
            c: {"as_is": keep_as_is[c], "pays": pays[c],
                "low": pays[c] - 1.96 * error[c], "high": pays[c] + 1.96 * error[c]}
            for c in cities.index}
        out["options"][name] = {
            "A": (keep_as_is.sum(),) * 3,
            "B": total(list(cities.index)),
            "C": total(["Bengaluru", "Mumbai"]),
            "D": (0.0, 0.0, 0.0),
            "Bengaluru only": total(["Bengaluru"]),
            "break_even_cities": keep}

    # How much of each refunded rupee can be lost before the option stops making money?
    for option in ("C", "Bengaluru only"):
        none, full = (out["options"][v][option][0] for v in ("Official", "Refunds cost 100%"))
        out["options"].setdefault("refund_limit", {})[option] = none / (none - full)

    # Orders per store-night if everyone pays, against the number that covers Rs 2,300.
    per_order = cities.margin_per_user / cities.orders_per_user
    expected = cities.all_users * cities.orders_per_user / cities.store_nights
    needed = cities.store_cost / cities.store_nights / per_order
    # Pausing only helps if closing the store at night really saves the money.
    avoidable = cities.all_users * cities.margin_per_user / cities.store_cost
    out["break_even"] = {
        c: {"per_order": per_order[c], "expected": expected[c], "needed": needed[c],
            "saving_needed": avoidable[c],
            # With 2 stores open instead of 4, the share of orders that must follow.
            "two_store_share": needed[c] * 2 / (expected[c] * 4)}
        for c in cities.index}
    return out


def main():
    con = duckdb.connect("data/zippto.duckdb", read_only=True)
    d = run(con)
    con.close()
    names = {
        "A": "A. Keep as is",
        "B": "B. Keep 4 cities, everyone pays",
        "C": "C. Keep Bengaluru and Mumbai, everyone pays",
        "D": "D. Stop all nights",
        "Bengaluru only": "Bengaluru only, everyone pays",
    }

    def cell(x):
        middle, low, high = x
        return f"{middle:,.0f}" if low == high else f"{middle:,.0f} ({low:,.0f} to {high:,.0f})"

    lines = [
        "# Comparing the options", "",
        "Written by `analysis/decision.py`. Do not edit by hand. Money is in rupees, for the 56 nights "
        "since launch, after store cost. Brackets show the 95% range.", "",
        "| Option | " + " | ".join(VIEWS.values()) + " |", "|---|" + "---:|" * len(VIEWS),
        *["| " + " | ".join([label] + [cell(d["options"][v][key]) for v in VIEWS.values()]) + " |"
          for key, label in names.items()], "",
        f"Refund limit: Bengaluru alone stays above zero until refunds cost {100 * d['options']['refund_limit']['Bengaluru only']:.0f}% "
        f"of their value. Bengaluru and Mumbai together stay above zero until {100 * d['options']['refund_limit']['C']:.0f}%.", "",
        "## Each city if everyone pays the Rs 25 fee", "",
        "| City | As it is now | Everyone pays | 95% range | If refunds cost 22% | If refunds cost 100% |",
        "|---|---:|---:|---:|---:|---:|",
        *[f"| {c} | {x['as_is']:,.0f} | {x['pays']:,.0f} | {x['low']:,.0f} to {x['high']:,.0f} | "
          f"{d['cities']['Refunds cost 22%'][c]['pays']:,.0f} | {d['cities']['Refunds cost 100%'][c]['pays']:,.0f} |"
          for c, x in d["cities"]["Official"].items()], "",
        "| City | Margin per paid order | Orders per store-night expected | Needed | "
        "Share of store cost that must be saved for a pause to pay | Orders that must follow if 2 of 4 stores open |",
        "|---|---:|---:|---:|---:|---:|",
        *[f"| {c} | {x['per_order']:.2f} | {x['expected']:.1f} | {x['needed']:.1f} | "
          f"{100 * x['saving_needed']:.0f}% | {100 * x['two_store_share']:.0f}% |"
          for c, x in d["break_even"].items()], "",
        "## Assumptions", "",
        "- \"Everyone pays\" gives every person the average result of the control group in their city.",
        "- Pausing a city saves the full Rs 2,300 per store per night. The cost sheet does not say how much "
        "is really saved, so the table shows the share needed.",
        "- Day orders do not change when nights stop. The data has no city where nights were stopped, so this is untested.", "",
    ]
    Path("docs/decision.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
