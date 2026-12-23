"""Compare the options for night delivery and write docs/decision.md.

Run analysis/experiment.py first. Every option covers the same 56 nights and the same costs.
"""
import os
from pathlib import Path

import duckdb
import numpy as np
from scipy import stats

ROOT = Path(__file__).parents[1]
os.chdir(ROOT)

# The cost sheet leaves out refunds and counts only 22% of each discount as a cost.
# Each view changes one or both: (share of a refund Zippto loses, share of a discount it pays).
VIEWS = {
    "Official": (0, 0.22),
    "Refunds cost 22%": (0.22, 0.22),
    "Refunds cost 100%": (1, 0.22),
    "Zippto pays all discounts": (0, 1),
    "All discounts, refunds cost 22%": (0.22, 1),
    "All discounts, refunds cost 100%": (1, 1),
}
FEE = 25


def run(con):
    people = con.execute(Path("sql/05_decision.sql").read_text(encoding="utf-8")).df()
    stores = con.execute("""
        SELECT city, count(*) AS nights, sum(store_cost) AS cost, stddev(orders) AS spread
        FROM store_nights GROUP BY city ORDER BY city""").df().set_index("city")
    everyone = people.groupby("city").size()
    paid = people[people.paid]
    paying = paid.groupby("city").size()
    out = {"cities": {}, "options": {}}

    for name, (refund_share, discount_share) in VIEWS.items():
        def value(rows):
            return (rows.night_margin - refund_share * rows.night_refund_amount
                    - (discount_share - 0.22) * rows.night_discount).groupby(rows.city)

        # Scale the average control-group person up to everyone in the city, then pay for the stores.
        pays = everyone * value(paid).mean() - stores.cost
        error = everyone * value(paid).std() / np.sqrt(paying)
        as_is = value(people).sum() - stores.cost

        def total(names):
            middle = pays[names].sum()
            spread = 1.96 * np.sqrt((error[names] ** 2).sum())
            return middle, middle - spread, middle + spread

        out["cities"][name] = {
            c: {"as_is": as_is[c], "pays": pays[c],
                "low": pays[c] - 1.96 * error[c], "high": pays[c] + 1.96 * error[c]}
            for c in stores.index}
        out["options"][name] = {
            "A": (as_is.sum(),) * 3,
            "B": total(list(stores.index)),
            "C": total(["Bengaluru", "Mumbai"]),
            "D": (0.0, 0.0, 0.0),
            "Bengaluru only": total(["Bengaluru"])}

    # How much of each refund, or of each discount, can Zippto carry before the option stops paying?
    out["refund_limit"], out["discount_limit"] = {}, {}
    for option in ("C", "Bengaluru only"):
        base, refunds, discounts = (out["options"][v][option][0] for v in
                                    ("Official", "Refunds cost 100%", "Zippto pays all discounts"))
        out["refund_limit"][option] = base / (base - refunds)
        out["discount_limit"][option] = 0.22 + 0.78 * base / (base - discounts)

    # Orders per store-night if everyone pays, against the number that covers Rs 2,300.
    orders = paid.groupby("city").night_orders
    per_order = paid.groupby("city").night_margin.sum() / orders.sum()
    expected = everyone * orders.mean() / stores.nights
    store_night_cost = stores.cost / stores.nights
    needed = store_night_cost / per_order
    # A 4-week trial can miss for two reasons: our estimate is off, or the 28 nights are unusual.
    estimate_error = everyone * orders.std() / np.sqrt(paying) / stores.nights
    trial_noise = stores.spread / np.sqrt(4 * 28)
    chance = stats.norm.sf((needed - expected) / np.hypot(estimate_error, trial_noise))
    out["break_even"] = {
        c: {"per_order": per_order[c], "expected": expected[c], "needed": needed[c],
            # Pausing only helps if closing the store at night really saves the money.
            "saving_needed": expected[c] / needed[c],
            # With 2 stores open instead of 4, the share of orders that must follow.
            "two_store_share": needed[c] * 2 / (expected[c] * 4),
            # The fee that would cover the cost if a higher fee lost no orders at all.
            "fee_needed": FEE + store_night_cost[c] / expected[c] - per_order[c],
            "trial_chance": chance[i]}
        for i, c in enumerate(stores.index)}
    return out


def main():
    con = duckdb.connect("data/zippto.duckdb", read_only=True)
    d = run(con)
    con.close()

    def cell(x):
        middle, low, high = x
        return f"{middle:,.0f}" if low == high else f"{middle:,.0f} ({low:,.0f} to {high:,.0f})"

    options = ["A", "B", "C", "D", "Bengaluru only"]
    lines = [
        "# Comparing the options", "",
        "Written by `analysis/decision.py`. Do not edit by hand. Money is in rupees, for the 56 nights "
        "since launch, after store cost. Brackets show the 95% range.", "",
        "- **A:** keep as is", "- **B:** keep 4 cities, everyone pays",
        "- **C:** keep Bengaluru and Mumbai, everyone pays", "- **D:** stop all nights", "",
        "| Costs counted | " + " | ".join(options) + " |", "|---|" + "---:|" * len(options),
        *["| " + " | ".join([view] + [cell(d["options"][view][o]) for o in options]) + " |" for view in VIEWS], "",
        "The cost sheet (\"Official\") leaves out refunds and counts only 22% of each discount as a cost. "
        "The other rows show what happens if Zippto carries more.", "",
        f"- **Refund limit:** Bengaluru alone stays above zero until refunds cost {100 * d['refund_limit']['Bengaluru only']:.0f}% of their value. "
        f"With Mumbai, the limit is {100 * d['refund_limit']['C']:.0f}%.",
        f"- **Discount limit:** Bengaluru alone stays above zero until Zippto pays {100 * d['discount_limit']['Bengaluru only']:.0f}% of each discount. "
        f"With Mumbai, the limit is {100 * d['discount_limit']['C']:.0f}%.", "",
        "## Each city if everyone pays the Rs 25 fee", "",
        "| City | As it is now | Everyone pays | 95% range | If refunds cost 22% | If refunds cost 100% | If Zippto pays all discounts |",
        "|---|---:|---:|---:|---:|---:|---:|",
        *[f"| {c} | {x['as_is']:,.0f} | {x['pays']:,.0f} | {x['low']:,.0f} to {x['high']:,.0f} | "
          + " | ".join(f"{d['cities'][v][c]['pays']:,.0f}" for v in ("Refunds cost 22%", "Refunds cost 100%", "Zippto pays all discounts")) + " |"
          for c, x in d["cities"]["Official"].items()], "",
        "| City | Margin per paid order | Orders per store-night expected | Needed | Fee needed if no orders are lost | "
        "Share of store cost that must be saved for a pause to pay | Orders that must follow if 2 of 4 stores open |",
        "|---|---:|---:|---:|---:|---:|---:|",
        *[f"| {c} | {x['per_order']:.2f} | {x['expected']:.1f} | {x['needed']:.1f} | {x['fee_needed']:.0f} | "
          f"{100 * x['saving_needed']:.0f}% | {100 * x['two_store_share']:.0f}% |"
          for c, x in d["break_even"].items()], "",
        "## The 4-week trial", "",
        "Each city is paused if it averages fewer orders than its own break-even. "
        f"On today's numbers, Mumbai has about a {100 * d['break_even']['Mumbai']['trial_chance']:.0f}% chance of passing and "
        f"Bengaluru is almost certain to pass ({100 * d['break_even']['Bengaluru']['trial_chance']:.0f}%).", "",
        "## Assumptions", "",
        "- \"Everyone pays\" gives every person the average result of the control group in their city.",
        "- Pausing a city saves the full Rs 2,300 per store per night. The cost sheet does not say how much "
        "is really saved, so the table shows the share needed.",
        "- Day orders do not change when nights stop. They did not fall when nights began (see `experiment.md`), "
        "but no city has stopped nights, so this is untested.", "",
    ]
    Path("docs/decision.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
