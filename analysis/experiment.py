"""Analyse the free-delivery experiment and write docs/experiment.md.

Run analysis/margin.py first. Everyone is compared by the group they were assigned to.
"""
import os
from pathlib import Path

import duckdb
import numpy as np
import statsmodels.formula.api as smf
from scipy import stats
from statsmodels.stats.multitest import multipletests

ROOT = Path(__file__).parents[1]
os.chdir(ROOT)

Z95 = 1.96


def compare(free, control):
    """Difference in averages between two groups, with a 95% interval and p-value.

    Welch's version, because the two groups need not vary by the same amount.
    """
    test = stats.ttest_ind(free, control, equal_var=False)
    low, high = test.confidence_interval(0.95)
    return {"free": free.mean(), "control": control.mean(), "diff": free.mean() - control.mean(),
            "low": low, "high": high, "p": test.pvalue}


def lift(free, control):
    """Percentage lift with a 95% interval, worked out on the log scale."""
    ratio = free.mean() / control.mean()
    error = np.sqrt(free.var() / len(free) / free.mean() ** 2
                    + control.var() / len(control) / control.mean() ** 2)
    return {"lift": 100 * (ratio - 1),
            "low": 100 * (ratio * np.exp(-Z95 * error) - 1),
            "high": 100 * (ratio * np.exp(Z95 * error) - 1),
            "p": 2 * stats.norm.sf(abs(np.log(ratio)) / error)}


def run(con):
    con.execute(Path("sql/04_experiment.sql").read_text(encoding="utf-8"))
    users = con.execute("SELECT * FROM experiment_users").df()
    free = users[users.experiment_group == "free_delivery"]
    control = users[users.experiment_group == "control"]
    r = {"users_free": len(free), "users_control": len(control)}

    # 1. Was the split fair? Compare group sizes with 50/50, then what people did before launch.
    r["split_p"] = stats.chisquare([len(free), len(control)]).pvalue
    by_city = users.groupby(["city", "experiment_group"]).size().unstack()
    r["city_p"] = stats.chi2_contingency(by_city).pvalue
    r["city_share"] = by_city / by_city.sum()
    r["pre_orders"] = compare(free.pre_orders, control.pre_orders)
    r["pre_gmv"] = compare(free.pre_gmv, control.pre_gmv)

    # 2. The four main results.
    r["conversion"] = compare((free.night_orders > 0).astype(float),
                              (control.night_orders > 0).astype(float))
    r["frequency"] = compare(free.night_orders, control.night_orders)
    r["margin"] = compare(free.night_margin, control.night_margin)

    # Order value is measured per order, and one person can place many orders. Those orders
    # are alike, so the error is grouped ("clustered") by person instead of treating them as new people.
    orders = con.execute("""
        SELECT o.customer_id, o.gmv, (e.experiment_group = 'free_delivery')::INT AS free
        FROM order_margin o JOIN experiment e USING (customer_id) WHERE o.is_night""").df()
    fit = smf.ols("gmv ~ free", orders).fit(
        cov_type="cluster", cov_kwds={"groups": orders.customer_id.astype("category").cat.codes})
    low, high = fit.conf_int().loc["free"]
    r["aov"] = {"free": orders.gmv[orders.free == 1].mean(), "control": orders.gmv[orders.free == 0].mean(),
                "diff": fit.params["free"], "low": low, "high": high, "p": fit.pvalues["free"]}

    # Testing four things gives four chances of a fluke, so the p-values are made stricter (Holm).
    main_results = ["conversion", "frequency", "aov", "margin"]
    adjusted = multipletests([r[m]["p"] for m in main_results], method="holm")[1]
    for name, p in zip(main_results, adjusted):
        r[name]["p_adjusted"] = p

    # 3. More buyers, or more orders per buyer?
    r["lift"] = lift(free.night_orders, control.night_orders)
    r["buyers_lift"] = lift((free.night_orders > 0).astype(float), (control.night_orders > 0).astype(float))
    r["per_buyer"] = lift(free.night_orders[free.night_orders > 0], control.night_orders[control.night_orders > 0])
    r["per_buyer"]["free"] = free.night_orders[free.night_orders > 0].mean()
    r["per_buyer"]["control"] = control.night_orders[control.night_orders > 0].mean()

    # 4. Does the effect fade? Lift for each week, then one test of the trend.
    weeks = con.execute("SELECT * FROM experiment_weeks").df()
    r["weekly"] = []
    for week, rows in weeks.groupby("week"):
        f = rows.night_orders[rows.experiment_group == "free_delivery"]
        c = rows.night_orders[rows.experiment_group == "control"]
        r["weekly"].append({"week": week, "free": f.mean(), "control": c.mean(), **lift(f, c)})

    # Each person gets a slope: how much their weekly night orders rise or fall per week.
    # Comparing slopes keeps one number per person, so repeat orders are not double counted.
    wide = weeks.pivot(index=["customer_id", "experiment_group"], columns="week", values="night_orders")
    centred = np.arange(1, 9) - 4.5
    slope = (wide * centred).sum(axis=1) / (centred ** 2).sum()
    group = wide.index.get_level_values("experiment_group")
    r["fade"] = compare(slope[group == "free_delivery"], slope[group == "control"])
    r["fade_without_week_1"] = _fade_from_week_2(wide, group)

    # 5. Did free nights change day orders? This is the fair test of a wider habit.
    r["day_orders"] = compare(free.day_orders, control.day_orders)
    r["day_margin"] = compare(free.day_margin, control.day_margin)

    # 6. Did early night buyers stay? This is descriptive, not a fair test: free delivery
    # brought in more early buyers, so the two sets of people are not alike.
    early = con.execute(Path("sql/06_retention.sql").read_text(encoding="utf-8")).df()
    is_free = early.experiment_group == "free_delivery"
    r["early_buyers"] = {"free": int(is_free.sum()), "control": int((~is_free).sum())}
    r["later_weeks"] = compare(early.later_weeks[is_free], early.later_weeks[~is_free])
    r["still_in_week_8"] = compare(early.ordered_in_week_8[is_free], early.ordered_in_week_8[~is_free])

    # 7. Does the offer work better for some people?
    users["before"] = np.select([users.pre_orders == 0, users.pre_orders <= 2, users.pre_orders <= 5],
                                ["0 orders before launch", "1-2 orders before", "3-5 orders before"], "6 or more before")
    r["segments"], r["segments_differ"] = [], {}
    for column in ("city", "before"):
        for name, rows in users.groupby(column):
            f, c = (rows[rows.experiment_group == g] for g in ("free_delivery", "control"))
            r["segments"].append({"name": name, "people": len(rows), **lift(f.night_orders, c.night_orders),
                                  "margin": f.night_margin.mean() - c.night_margin.mean()})
        model = smf.ols(f"night_orders ~ free * C({column})",
                        users.assign(free=(users.experiment_group == "free_delivery").astype(int))).fit(cov_type="HC1")
        extra = [name for name in model.params.index if name.startswith("free:")]
        r["segments_differ"][column] = float(model.f_test(", ".join(f"{name} = 0" for name in extra)).pvalue)

    # 8. Did nights just move orders from the day? Compare daily totals before and after launch.
    days = con.execute(Path("sql/06_day_orders.sql").read_text(encoding="utf-8")).df()
    after = days.since_launch
    r["days_after_launch"] = {k: {"after": days[k][after].mean(), "before": days[k][~after].mean(),
                                  "p": stats.ttest_ind(days[k][after], days[k][~after], equal_var=False).pvalue}
                              for k in ("day_orders", "late_evening_orders")}
    return r


def _fade_from_week_2(wide, group):
    """The same trend test without launch week, in case week 1 alone drives the result."""
    later = wide[list(range(2, 9))]
    centred = np.arange(2, 9) - 5
    slope = (later * centred).sum(axis=1) / (centred ** 2).sum()
    return compare(slope[group == "free_delivery"], slope[group == "control"])


def p_text(p):
    return "< 0.001" if p < 0.001 else f"{p:.3f}"


def main():
    con = duckdb.connect("data/zippto.duckdb")
    r = run(con)
    con.close()

    def row(name, x, digits=2, scale=1, adjusted=True):
        f = f"{{:,.{digits}f}}"
        cells = [name] + [f.format(scale * x[k]) for k in ("free", "control", "diff")]
        cells += [f"{f.format(scale * x['low'])} to {f.format(scale * x['high'])}", p_text(x["p"])]
        if adjusted:
            cells.append(p_text(x["p_adjusted"]))
        return "| " + " | ".join(cells) + " |"

    lines = [
        "# The free-delivery experiment", "",
        "Written by `analysis/experiment.py`. Do not edit by hand. Money is in rupees. "
        "Everyone assigned is counted, including people who never ordered at night.", "",
        "## Was the split fair?", "",
        f"- Group sizes: {r['users_free']:,} free delivery, {r['users_control']:,} control. "
        f"A 50/50 split would give a gap this big or bigger often (p = {r['split_p']:.2f}).",
        f"- City mix: no real difference (p = {r['city_p']:.2f}).",
        f"- Orders before launch: {r['pre_orders']['free']:.3f} vs {r['pre_orders']['control']:.3f} "
        f"(p = {r['pre_orders']['p']:.2f}).",
        f"- GMV before launch: {r['pre_gmv']['free']:,.0f} vs {r['pre_gmv']['control']:,.0f} "
        f"(p = {r['pre_gmv']['p']:.2f}).", "",
        "## Main results", "",
        "| Result | Free delivery | Control | Difference | 95% interval | p | p, adjusted for 4 tests |",
        "|---|---:|---:|---:|---:|---:|---:|",
        row("Placed any night order, %", r["conversion"], 2, 100),
        row("Night orders per person", r["frequency"], 4),
        row("Night order value", r["aov"]),
        row("Night margin per person, before store cost", r["margin"]), "",
        "## Where the extra orders come from", "",
        f"- All night orders per person: {r['lift']['lift']:+.1f}% ({r['lift']['low']:.1f}% to {r['lift']['high']:.1f}%).",
        f"- More buyers: {r['buyers_lift']['lift']:+.1f}% ({r['buyers_lift']['low']:.1f}% to {r['buyers_lift']['high']:.1f}%).",
        f"- More orders per buyer: {r['per_buyer']['lift']:+.1f}% ({r['per_buyer']['low']:.1f}% to {r['per_buyer']['high']:.1f}%), "
        f"from {r['per_buyer']['control']:.2f} to {r['per_buyer']['free']:.2f}.", "",
        "## Does the effect fade?", "",
        "| Week | Free delivery | Control | Lift, % | 95% interval |", "|---:|---:|---:|---:|---:|",
        *[f"| {w['week']} | {w['free']:.4f} | {w['control']:.4f} | {w['lift']:.1f} | {w['low']:.1f} to {w['high']:.1f} |"
          for w in r["weekly"]], "",
        f"Trend test: each week, the gap between the groups shrinks by {-r['fade']['diff']:.5f} night orders per person "
        f"(p: {p_text(r['fade']['p'])}). "
        f"Without launch week, the shrinkage is {-r['fade_without_week_1']['diff']:.5f} (p: {p_text(r['fade_without_week_1']['p'])}).", "",
        "## Did free nights change day orders?", "",
        "| Result | Free delivery | Control | Difference | 95% interval | p |", "|---|---:|---:|---:|---:|---:|",
        row("Day orders per person", r["day_orders"], 3, adjusted=False),
        row("Day margin per person", r["day_margin"], 2, adjusted=False), "",
        "## Did early night buyers stay?", "",
        f"{r['early_buyers']['free']:,} people in the free group and {r['early_buyers']['control']:,} in the control group ordered at night "
        "in the first 2 weeks.", "",
        "| Of those people | Free delivery | Control | Difference | 95% interval | p |", "|---|---:|---:|---:|---:|---:|",
        row("Ordered at night in week 8, %", r["still_in_week_8"], 1, 100, adjusted=False),
        row("Share of weeks 3 to 8 with a night order, %", r["later_weeks"], 1, 100, adjusted=False), "",
        "This is weaker than the main test. Free delivery brought in more early buyers, so the two sets of people are not alike.", "",
        "## Does it work better for some people?", "",
        "| Group | People | Lift in night orders, % | 95% interval | Margin per person, free minus control |", "|---|---:|---:|---:|---:|",
        *[f"| {x['name']} | {x['people']:,} | {x['lift']:.1f} | {x['low']:.1f} to {x['high']:.1f} | {x['margin']:.2f} |" for x in r["segments"]], "",
        f"The lifts do not clearly differ between cities (p = {r['segments_differ']['city']:.2f}) or by orders before launch "
        f"(p = {r['segments_differ']['before']:.2f}). Free delivery lost margin in every group.", "",
        "## Did nights take orders from the day?", "",
        "| Orders per day, all cities | 8 weeks before | 8 weeks after | p |", "|---|---:|---:|---:|",
        *[f"| {name} | {x['before']:,.0f} | {x['after']:,.0f} | {x['p']:.2f} |" for name, x in
          (("Day orders (04:00 to midnight)", r["days_after_launch"]["day_orders"]),
           ("Late evening (22:00 to midnight)", r["days_after_launch"]["late_evening_orders"]))], "",
        "Day orders did not fall when nights began, so night orders look new, not moved. The small rise is not a sign of a night habit: "
        "it came from people who never ordered at night (see `habit_and_forecast.md`). There is no city without nights to compare with, "
        "so other changes over the same weeks can't be ruled out.", "",
        "## Could this be wrong?", "",
        "- **Eight weeks is short.** The lift was still falling in week 8, so the long-run effect is unknown.",
        "- **We don't know who saw the offer.** The data shows who was assigned free delivery, not who noticed it. "
        "The result is the effect of offering it, which is what the decision needs.",
        "- **Orders per buyer is a weaker comparison.** Free delivery may change who becomes a buyer, "
        "so buyers in the two groups need not be alike.",
        "- **What a habit would look like:** take the free offer away and see whether that group keeps ordering more. "
        "Nobody lost the offer in these 8 weeks, so the data can't show this.", "",
    ]
    Path("docs/experiment.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
