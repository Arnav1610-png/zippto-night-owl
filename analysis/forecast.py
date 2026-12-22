"""Habit check and 4-week night forecast. Writes docs/habit_and_forecast.md.

Run analysis/experiment.py first. The forecast assumes nothing changes: four cities,
and the same half of customers still get free delivery.
"""
import os
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).parents[1]
os.chdir(ROOT)

CITIES = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]


# Four simple methods. Each takes the weeks seen so far (one row per week) and predicts
# weekly orders for later weeks. `free` and `control` are tables with a column per city.

def last_week(free, control, future):
    return pd.DataFrame([(free + control).iloc[-1]] * len(future), index=future)


def last_four_weeks(free, control, future):
    return pd.DataFrame([(free + control).tail(4).mean()] * len(future), index=future)


def straight_line(free, control, future):
    total = free + control
    fits = {c: np.polyfit(total.index, total[c], 1) for c in total}
    return pd.DataFrame({c: np.polyval(fits[c], future) for c in total}, index=future)


def fading_offer(free, control, future):
    """The paying group stays at its average; the free group's extra orders keep shrinking."""
    level = control.mean()
    # Extra orders in the free group, all cities together, because one city alone is too noisy.
    extra = free.sum(axis=1) / control.sum().sum() * len(control) - 1
    # Fit extra = start x keep^(week - 1) by trying many values of `keep`.
    best = None
    for keep in np.linspace(0.30, 1.00, 71):
        curve = keep ** (extra.index.to_numpy() - 1)
        start = (extra * curve).sum() / (curve ** 2).sum()
        miss = ((extra - start * curve) ** 2).sum()
        if best is None or miss < best[0]:
            best = (miss, start, keep)
    _, start, keep = best
    return pd.DataFrame([level * (2 + start * keep ** (w - 1)) for w in future], index=future)


METHODS = {"Same as last week": last_week, "Average of last 4 weeks": last_four_weeks,
           "Straight line": straight_line, "Fading offer": fading_offer}


def run(con):
    habit = con.execute(Path("sql/06_habit.sql").read_text(encoding="utf-8")).df()
    weekly = con.execute(Path("sql/06_weekly_nights.sql").read_text(encoding="utf-8")).df()
    free, control = (
        weekly[weekly.experiment_group == g].pivot(index="week", columns="city", values="night_orders")[CITIES]
        for g in ("free_delivery", "control"))
    actual = free + control

    # Pretend we are standing at the end of week 4, 5, 6 and 7, and predict the weeks after.
    misses = []
    for seen in (4, 5, 6, 7):
        future = list(range(seen + 1, 9))
        for name, method in METHODS.items():
            guess = method(free.loc[:seen], control.loc[:seen], future)
            for week in future:
                for city in CITIES:
                    misses.append((name, seen, week, city, guess.loc[week, city], actual.loc[week, city]))
    misses = pd.DataFrame(misses, columns=["method", "seen", "week", "city", "guess", "actual"])
    misses["error"] = misses.guess / misses.actual - 1
    scores = (misses.assign(size=misses.error.abs()).groupby("method")["size"].mean() * 100).sort_values()
    winner = scores.index[0]

    future = [9, 10, 11, 12]
    forecast = METHODS[winner](free, control, future)
    others = {name: method(free, control, future).sum().sum() for name, method in METHODS.items()}
    # Range: the typical miss in the held-out weeks, doubled (about 95% if misses are bell-shaped).
    won = misses[misses.method == winner]
    city_miss = 1.96 * np.sqrt((won.error ** 2).groupby(won.city).mean())
    totals = won.groupby(["seen", "week"])[["guess", "actual"]].sum()
    total_miss = 1.96 * np.sqrt(((totals.guess / totals.actual - 1) ** 2).mean())
    return {"habit": habit, "weekly": actual, "scores": scores, "winner": winner,
            "forecast": forecast, "city_miss": city_miss, "total_miss": total_miss, "others": others}


def main():
    con = duckdb.connect("data/zippto.duckdb", read_only=True)
    r = run(con)
    con.close()
    f, h = r["forecast"], r["habit"].set_index("who")
    night, never = h.loc["Ordered at night"], h.loc["Never ordered at night"]
    gap = night.change - never.change
    gap_error = 1.96 * np.hypot(night.change_error, never.change_error)
    r["habit_gap"] = (gap, gap - gap_error, gap + gap_error)
    dates = ["23-29 Nov", "30 Nov-6 Dec", "7-13 Dec", "14-20 Dec"]

    def band(value, miss):
        return f"{value:,.0f} ({value * (1 - miss):,.0f} to {value * (1 + miss):,.0f})"

    lines = [
        "# Do night users order more by day? And what comes next?", "",
        "Written by `analysis/forecast.py`. Do not edit by hand.", "",
        "## Night users against everyone else", "",
        "The fair test is the experiment (see `experiment.md`): free nights did not change day orders. "
        "This second view compares people who chose to order at night with those who did not.", "",
        "| Group | People | Day orders, 8 weeks before | Day orders, 8 weeks after | Change |", "|---|---:|---:|---:|---:|",
        *[f"| {who} | {x.people:,.0f} | {x.day_orders_before:.3f} | {x.day_orders_after:.3f} | {x.change:+.3f} |"
          for who, x in h.iterrows()], "",
        f"Difference in change: {gap:+.3f} day orders per person (95% range {gap - gap_error:+.3f} to {gap + gap_error:+.3f}).", "",
        "It is weaker than the experiment because people picked their own group.", "",
        "## Night orders for the next 4 weeks", "",
        "Assumes nothing changes: four cities open, and the same half of customers get free delivery.", "",
        "| Method | Average miss on held-out weeks |", "|---|---:|",
        *[f"| {name} | {score:.1f}% |" for name, score in r["scores"].items()], "",
        f"Best method: **{r['winner']}**.", "",
        "| Week | " + " | ".join(CITIES) + " | All cities |", "|---|" + "---:|" * 5,
        *["| " + " | ".join([d] + [band(f.loc[w, c], r["city_miss"][c]) for c in CITIES]
                            + [band(f.loc[w].sum(), r["total_miss"])]) + " |" for d, w in zip(dates, f.index)],
        "| **4 weeks** | " + " | ".join([f"**{f[c].sum():,.0f}**" for c in CITIES] + [f"**{f.sum().sum():,.0f}**"]) + " |", "",
        "Four-week total from each method: " + "; ".join(f"{n} {v:,.0f}" for n, v in r["others"].items()) + ".", "",
        "Eight weeks can support a guess about the next four. They cannot show holidays, festivals, "
        "weather or new competitors, because none can be separated out in so short a time.", "",
    ]
    Path("docs/habit_and_forecast.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
