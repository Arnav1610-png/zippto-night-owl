"""Can the 4-week night forecast be made better, and what happens in other scenarios?

Run it after analysis/run_all.py. It only reads the database. It writes docs/forecast_lab.md, the pictures
docs/images/forecast_lab_*.svg and app/data/forecast_scenarios.json. The published forecast in analysis/forecast.py
is not changed.

THE PLAN, written down and committed before any new method was scored (25 December 2026).
Only the scores of the four published methods were known at that point.

Methods, 8 in all:
 1. Same as last week (published)          2. Average of last 4 weeks (published)
 3. Straight line (published)              4. Fading offer (published)
 5. Count model: one steady level for each city, and one shared fade for the free group, fitted to counts.
 6. Smoothing: recent weeks count more. One weight for all four cities, chosen on the weeks seen so far.
 7. New and returning customers: first-time customers run out, returning ones order at a steady pace.
 8. Average of methods 1, 5, 6 and 7.

Test: stand at the end of weeks 3, 4, 5, 6 and 7 and predict up to 4 weeks ahead. That is 14 predicted weeks in
4 cities. The score is the average miss, in %, for each city and week.

Rule: a method beats "Same as last week" only if
 (a) its score is better by more than the lucky gap: the lead that the best of seven rivals would show in only 1 of
     20 simulated 8-week histories if none of them were really better, and
 (b) it is better from at least 3 of the 5 starting points.
If nothing wins, "Same as last week" stays and only its range is improved.

Scenarios always use the count model, whoever wins, because "Same as last week" cannot say what paying or free
customers would do. Its answer for "nothing changes" is shown next to the winner's, so any gap is visible.
"""
import os
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).parents[1]
os.chdir(ROOT)
sys.path.insert(0, str(ROOT / "analysis"))

CITIES = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
SEED = 20261225
STARTS = (3, 4, 5, 6, 7)  # the weeks we pretend to stand at the end of

# Everything below works on many histories at once. The numbers of a history are laid out as
# [history, group (0 pays, 1 free), city, week]: "orders", "new" customers, and orders from "returning" customers.


def load(con):
    """The one real history, and how many people each group has in each city."""
    rows = con.execute("""
        WITH nights AS (
            SELECT customer_id, city, date_diff('day', DATE '2026-09-28', order_date) // 7 AS week
            FROM order_margin WHERE is_night
        ), firsts AS (SELECT customer_id, min(week) AS first_week FROM nights GROUP BY customer_id)
        SELECT (e.experiment_group = 'free_delivery')::INT AS free, n.city, n.week, count(*) AS orders,
               count(DISTINCT n.customer_id) FILTER (WHERE f.first_week = n.week) AS new,
               count(*) FILTER (WHERE f.first_week < n.week) AS returning
        FROM nights n JOIN firsts f USING (customer_id) JOIN experiment e USING (customer_id) GROUP BY ALL""").fetchall()
    real = {name: np.zeros((1, 2, 4, 8)) for name in ("orders", "new", "returning")}
    for free, city, week, orders, new, returning in rows:
        spot = (0, free, CITIES.index(city), week)
        real["orders"][spot], real["new"][spot], real["returning"][spot] = orders, new, returning
    people = np.zeros((2, 4))
    for free, city, count in con.execute("SELECT (experiment_group = 'free_delivery')::INT, city, count(*) FROM experiment_users GROUP BY ALL").fetchall():
        people[free, CITIES.index(city)] = count
    return real, people


def seen(history, weeks):
    """Only the first weeks of a history."""
    return {name: values[..., :weeks] for name, values in history.items()}


# ---------- The eight methods. Each returns orders as [history, city, week ahead]. ----------

def last_week(h, people, ahead):
    return np.repeat(h["orders"].sum(1)[..., -1:], ahead, axis=-1)


def last_four_weeks(h, people, ahead):
    return np.repeat(h["orders"].sum(1)[..., -4:].mean(-1, keepdims=True), ahead, axis=-1)


def straight_line(h, people, ahead):
    total = h["orders"].sum(1)
    week = np.arange(total.shape[-1]) - (total.shape[-1] - 1) / 2
    slope = (total * week).sum(-1, keepdims=True) / (week ** 2).sum()
    return total.mean(-1, keepdims=True) + slope * (week[-1] + np.arange(1, ahead + 1))


def fading_offer(h, people, ahead):
    """The published method: the paying group stays at its average, and the free group's extra orders keep shrinking."""
    pays, free = h["orders"][:, 0], h["orders"][:, 1]
    weeks = pays.shape[-1]
    extra = free.sum(1) / pays.sum((1, 2))[:, None] * weeks - 1
    keep = np.linspace(0.30, 1.00, 71)
    curve = keep[:, None] ** np.arange(weeks)
    start = extra @ curve.T / (curve ** 2).sum(1)
    miss = (extra ** 2).sum(1)[:, None] - start ** 2 * (curve ** 2).sum(1)
    best = miss.argmin(1)
    start, keep = start[np.arange(len(best)), best], keep[best]
    later = keep[:, None] ** (weeks + np.arange(ahead))
    return pays.mean(-1)[..., None] * (2 + start[:, None] * later)[:, None, :]


# The count model tries every pair of: how many extra orders free delivery starts with, and how much of that is kept each week.
STARTS_WITH, KEEPS = (grid.ravel() for grid in np.meshgrid(np.linspace(0, 1.2, 121), np.linspace(0, 1, 51), indexing="ij"))


def fit_counts(h, people):
    """The most likely level for each city (orders per paying person per week), start and keep, if orders are chance around them."""
    orders = h["orders"]
    weeks = orders.shape[-1]
    lift = 1 + STARTS_WITH[:, None] * KEEPS[:, None] ** np.arange(weeks)
    exposure = people[0][:, None] * weeks + people[1][:, None] * lift.sum(1)  # [city, pair]
    city_total, free_total = orders.sum((1, 3)), orders[:, 1].sum(1)
    likelihood = free_total @ np.log(lift).T - city_total @ np.log(exposure)
    best = likelihood.argmax(1)
    return city_total / exposure[:, best].T, STARTS_WITH[best], KEEPS[best]


def count_model(h, people, ahead):
    level, start, keep = fit_counts(h, people)
    weeks = h["orders"].shape[-1]
    lift = 1 + start[:, None] * keep[:, None] ** (weeks + np.arange(ahead))
    return level[..., None] * (people[0][:, None] + people[1][:, None] * lift[:, None, :])


def smoothing(h, people, ahead):
    total = h["orders"].sum(1)
    best = np.full(len(total), np.inf)
    answer = np.zeros(total.shape[:2])
    for weight in np.arange(1, 21) / 20:
        level, miss = total[..., 0], 0
        for week in range(1, total.shape[-1]):
            miss = miss + ((total[..., week] - level) ** 2 / total.mean(-1)).sum(1)
            level = weight * total[..., week] + (1 - weight) * level
        better = miss < best
        best = np.where(better, miss, best)
        answer = np.where(better[:, None], level, answer)
    return np.repeat(answer[..., None], ahead, axis=-1)


def new_and_returning(h, people, ahead):
    """For each group: known customers order at the pace of the last 4 weeks, and first-time customers run out at that same pace."""
    orders, new, returning = (h[name].sum(2) for name in ("orders", "new", "returning"))  # [history, group, week]
    weeks = orders.shape[-1]
    known = new.cumsum(-1)
    recent = slice(max(1, weeks - 4), weeks)
    pace = returning[..., recent].sum(-1) / known[..., :-1][..., recent.start - 1:].sum(-1)
    fall = np.exp(-pace)
    first = new.sum(-1) / (fall[..., None] ** np.arange(weeks)).sum(-1)
    each = (orders - returning).sum(-1) / new.sum(-1)  # orders by a first-time customer in that first week
    base, out = known[..., -1], []
    for step in range(ahead):
        arriving = first * fall ** (weeks + step)
        out.append(base * pace + arriving * each)
        base = base + arriving
    share = h["orders"].sum(-1) / h["orders"].sum((-1, -2))[..., None]  # each city's part of its group
    return (np.stack(out, -1)[:, :, None, :] * share[..., None]).sum(1)


def average_of_four(h, people, ahead):
    return np.mean([m(h, people, ahead) for m in (last_week, count_model, smoothing, new_and_returning)], axis=0)


METHODS = {"Same as last week": last_week, "Average of last 4 weeks": last_four_weeks, "Straight line": straight_line,
           "Fading offer": fading_offer, "Count model": count_model, "Smoothing": smoothing,
           "New and returning customers": new_and_returning, "Average of four": average_of_four}
SIMPLE = "Same as last week"


# ---------- Made-up histories that follow the same rules as the real one ----------

def make_histories(level, start, keep, people, weeks, count, rng, pace):
    """Histories made by chance alone. Two things are luck: how many night customers land in each half, and on which
    nights they happen to order. Each night customer orders at a steady pace; free delivery speeds that up, and fades."""
    night_customers = rng.binomial(people.astype(int), np.broadcast_to(level / pace, (count, 2, 4)))
    unseen, known = night_customers.astype(float), np.zeros((count, 2, 4))
    out = {name: np.zeros((count, 2, 4, weeks)) for name in ("orders", "new", "returning")}
    for week in range(weeks):
        speed = pace * np.array([1, 1 + start * keep ** week])[None, :, None]
        new = rng.binomial(unseen.astype(int), np.broadcast_to(1 - np.exp(-speed), unseen.shape))
        # A first-time customer orders at least once, and sometimes again in the same week.
        again = rng.poisson(new * (speed / (1 - np.exp(-speed)) - 1))
        returning = rng.poisson(known * speed)
        out["new"][..., week], out["returning"][..., week], out["orders"][..., week] = new, returning, returning + new + again
        unseen, known = unseen - new, known + new
    return out
