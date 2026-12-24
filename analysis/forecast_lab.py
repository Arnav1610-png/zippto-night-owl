"""Can the 4-week night forecast be made better, and what happens in other scenarios?

Run it after analysis/run_all.py. It only reads the database. It writes docs/forecast_lab.md, the pictures
docs/images/forecast_lab_*.svg and app/data/forecast_scenarios.json. analysis/forecast.py takes its 95% range from here.

THE PLAN, written down and committed before any new method was scored (24 December 2026).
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
import json
import os
import sys
from pathlib import Path

import duckdb
import numpy as np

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
    nights they happen to order. Each night customer orders at a steady pace; free delivery speeds that up, and fades.
    Returns the histories, and how many night customers each half really has, which no forecaster can see."""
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
    return out, night_customers


def fitted(real, people):
    """The rules the real history seems to follow: level, start, keep, and the pace of one night customer."""
    level, start, keep = fit_counts(real, people)
    paying = {name: values[0, 0].sum(0) for name, values in real.items()}
    pace = paying["returning"][1:].sum() / paying["new"].cumsum()[:-1].sum()
    return level[0], start[0], keep[0], pace


# ---------- Part 1: the test ----------

def test_methods(h, people, starts=STARTS):
    """Stand at the end of each start week and predict up to 4 weeks. Returns errors in % of what happened, as
    {method: (city errors [history, test, city], all-cities errors [history, test])}, and the tests as (start, weeks ahead)."""
    tests = [(s, a) for s in starts for a in range(1, min(4, 8 - s) + 1)]
    actual = h["orders"].sum(1)
    out = {}
    for name, method in METHODS.items():
        city, total = [], []
        for s in starts:
            ahead = min(4, 8 - s)
            guess, truth = method(seen(h, s), people, ahead), actual[..., s:s + ahead]
            city.append(100 * (guess / truth - 1))
            total.append(100 * (guess.sum(1) / truth.sum(1) - 1))
        out[name] = np.moveaxis(np.concatenate(city, -1), 1, 2), np.concatenate(total, -1)
    return out, tests


def scores(errors):
    """The average miss for each city and week: one number for each history."""
    return {name: np.abs(city).mean((1, 2)) for name, (city, _) in errors.items()}


def published_range(h, starts=(4, 5, 6, 7)):
    """The range rule of analysis/forecast.py, for "Same as last week": 1.96 x the typical miss in the tests, for each city and for the total."""
    actual = h["orders"].sum(1)
    city, total = [], []
    for s in starts:
        guess, truth = actual[..., s - 1:s], actual[..., s:]
        city.append(guess / truth - 1)
        total.append(guess.sum(1) / truth.sum(1) - 1)
    return 1.96 * np.sqrt((np.concatenate(city, -1) ** 2).mean(-1)), 1.96 * np.sqrt((np.concatenate(total, -1) ** 2).mean(-1))


def make_like(h, people, weeks, count, rng):
    """Made-up histories that follow the rules a real one seems to follow."""
    level, start, keep, pace = fitted(h, people)
    return make_histories(level, start, keep, people, weeks, count, rng, pace)


def middle_95(differences):
    return np.quantile(differences, (0.025, 0.975), axis=0)


def with_range(h, people, method, ahead=4, count=4000, seed=SEED):
    """A method's forecast with a 95% range: make histories like this one, let the method forecast each, and see how far off it is.
    Returns {"city": (middle, low, high) as [city, week], "total": as [week], "sum": the weeks added up}."""
    weeks = h["orders"].shape[-1]
    made, _ = make_like(h, people, weeks + ahead, count, np.random.default_rng(seed))
    truth, guess = made["orders"].sum(1)[..., weeks:], method(seen(made, weeks), people, ahead)
    ours = method(h, people, ahead)[0]
    out = {"city": (ours, *(ours + middle_95(truth - guess))), "total": (ours.sum(0), *(ours.sum(0) + middle_95((truth - guess).sum(1))))}
    out["sum"] = (ours.sum(), *(ours.sum() + middle_95((truth - guess).sum((1, 2)))))
    out["city sum"] = (ours.sum(1), *(ours.sum(1) + middle_95((truth - guess).sum(2))))
    return out


def weekly_range(real, people, method=last_week):
    """One 95% range that holds for any of the next 4 weeks, to the nearest 10: the range the report and the dashboard show."""
    r = with_range(real, people, method)
    places = {"All cities": (r["total"][1], r["total"][2]), **{city: (r["city"][1][c], r["city"][2][c]) for c, city in enumerate(CITIES)}}
    return {place: (int(round(low.min(), -1)), int(round(high.max(), -1))) for place, (low, high) in places.items()}


def held(real, people):
    """In the real tests, how often did each method's 95% range hold the answer? Each range uses only the weeks seen by then."""
    actual, out = real["orders"].sum(1)[0], {}
    for name, method in METHODS.items():
        city, total, width = [], [], []
        for s in STARTS:
            ahead = min(4, 8 - s)
            r = with_range(seen(real, s), people, method, ahead, count=1500, seed=SEED + s)
            truth = actual[:, s:s + ahead]
            city.append((truth >= r["city"][1]) & (truth <= r["city"][2]))
            total.append((truth.sum(0) >= r["total"][1]) & (truth.sum(0) <= r["total"][2]))
            width.append((r["total"][2] - r["total"][1]) / 2 / r["total"][0])
        out[name] = {"city": np.concatenate(city, 1).mean(), "total": np.concatenate(total).mean(), "width": 100 * np.concatenate(width).mean()}
    return out


def part_1(real, people, count=4000):
    """Everything about the methods and their ranges."""
    level, start, keep, pace = fitted(real, people)
    errors, tests = test_methods(real, people)
    published, _ = test_methods(real, people, (4, 5, 6, 7))
    r = {"fit": {"level": level, "start": start, "keep": keep, "pace": pace}, "tests": tests,
         "score": {k: v[0] for k, v in scores(errors).items()}, "published_score": {k: v[0] for k, v in scores(published).items()}}
    from_week, ahead = np.array(tests).T
    r["methods"] = {}
    for name, (city, total) in errors.items():
        by_test = np.abs(city[0]).mean(1)
        r["methods"][name] = {"miss": r["score"][name], "total_miss": np.abs(total[0]).mean(), "lean": total[0].mean(),
                              "ahead": [by_test[ahead == a].mean() for a in (1, 2, 3, 4)], "from": [by_test[from_week == s].mean() for s in STARTS]}
    # How big a lead can luck give? Take many made-up histories, remove each rival's true lead, and look at the best of the seven.
    made, night_customers = make_histories(level, start, keep, people, 12, count, np.random.default_rng(SEED), pace)
    first_8 = seen(made, 8)
    simulated = scores(test_methods(first_8, people)[0])
    rivals = [name for name in METHODS if name != SIMPLE]
    leads = np.stack([simulated[SIMPLE] - simulated[name] for name in rivals], -1)
    r["lucky_gap"] = np.quantile((leads - leads.mean(0)).max(1), 0.95)
    r["lead"] = {name: r["score"][SIMPLE] - r["score"][name] for name in rivals}
    r["better_from"] = {name: sum(a < b for a, b in zip(r["methods"][name]["from"], r["methods"][SIMPLE]["from"])) for name in rivals}
    r["winners"] = [name for name in rivals if r["lead"][name] > r["lucky_gap"] and r["better_from"][name] >= 3]
    r["expected"] = {name: values.mean() for name, values in simulated.items()}
    best = rivals.index("Count model")
    r["count_model_true_lead"], r["count_model_proved"] = leads[:, best].mean(), (leads[:, best] > r["lucky_gap"]).mean()
    r["count_model_own_gap"] = np.quantile(leads[:, best] - leads[:, best].mean(), 0.95)  # if it were the only rival
    r["simple_this_lucky"] = (simulated[SIMPLE] <= r["score"][SIMPLE]).mean()
    # The best anyone could do: know every rule and every night customer, and miss only by which nights they pick.
    speed = pace * np.stack([np.ones(12), 1 + start * keep ** np.arange(12)])
    perfect = (night_customers[..., None] * speed[None, :, None, :]).sum(1)
    actual = made["orders"].sum(1)
    r["best_possible"] = 100 * np.abs(perfect / actual - 1)[..., 3:8].mean()
    r["best_possible_total"] = 100 * np.abs(perfect.sum(1) / actual.sum(1) - 1)[..., 3:8].mean()
    # The published range: its own rule, and what a fixed range of that size would hold.
    city_now, total_now = published_range(real)
    r["published_range"] = {"city": 100 * city_now[0], "total": 100 * total_now[0]}
    last, later = actual[..., 7], actual[..., 8:]
    off_total, off_city = np.abs(later.sum(1) / last.sum(1)[:, None] - 1), np.abs(later / last[..., None] - 1)
    r["published_holds"] = {"total": (off_total <= total_now[0]).mean(), "city": (off_city <= city_now[0][None, :, None]).mean((0, 2))}
    r["needed_range"] = {"total": 100 * np.quantile(off_total, 0.95), "city": 100 * np.quantile(off_city, 0.95, axis=(0, 2))}
    r["rule_this_narrow"] = (published_range(first_8)[1] <= total_now[0]).mean()
    r["held"] = held(real, people)
    r["simple"], r["now"] = with_range(real, people, last_week), weekly_range(real, people)
    return r


# ---------- Part 2: the scenarios ----------

STORES, STORE_NIGHT_COST = 4, 2300  # night stores in each city, and what one costs for one night
WEEKS = ["23-29 Nov", "30 Nov-6 Dec", "7-13 Dec", "14-20 Dec"]
TRIAL_WEEKS = ["4-10 Jan", "11-17 Jan", "18-24 Jan", "25-31 Jan"]
PAYS, FREE = 0, 1


def load_money(con):
    """What one night order earns before store cost, for paying and free orders in each city: average, spread, and how many we saw."""
    money = np.zeros((3, 2, 4))
    for free, city, average, spread, count in con.execute("""
            SELECT (e.experiment_group = 'free_delivery')::INT, m.city, avg(m.margin + m.store_cost), stddev(m.margin + m.store_cost), count(*)
            FROM order_margin m JOIN experiment e USING (customer_id) WHERE m.is_night GROUP BY ALL""").fetchall():
        money[:, free, CITIES.index(city)] = average, spread, count
    return money


def scenario(name, kind, assumption, speed, fees, cities=(0, 1, 2, 3), first_week=8, weeks=WEEKS):
    """speed(start, keep, week) says how fast the paying half and the free half order, compared with a paying customer."""
    return {"name": name, "kind": kind, "assumption": assumption, "speed": speed, "fees": fees, "cities": list(cities),
            "first_week": first_week, "weeks": weeks}


def scenarios(average_lift):
    fading = lambda start, keep, week: 1 + start * keep ** week
    steady = lambda start, keep, week: 1.0
    now = lambda start, keep, week: (1.0, fading(start, keep, week))
    everyone_pays = lambda start, keep, week: (1.0, 1.0)
    return {
        "1": scenario("Nothing changes: half still get free delivery", "Measured", "What is left of the free-delivery effect keeps fading as it has so far.", now, (PAYS, FREE)),
        "2": scenario("Everyone pays Rs 25, all four cities", "Measured", "The free half orders like the paying half once it has to pay.", everyone_pays, (PAYS, PAYS)),
        "3": scenario("Our plan: Bengaluru and Mumbai, everyone pays", "Measured", "Pausing a city saves its whole store cost, and the free half orders like the paying half.", everyone_pays, (PAYS, PAYS), (0, 1)),
        "4a": scenario("Everyone gets free delivery, and the early excitement repeats", "Assumed", "The newly offered half reacts just as the first half did in its first weeks.",
                       lambda start, keep, week: (fading(start, keep, week - 8), fading(start, keep, week)), (FREE, FREE)),
        "4b": scenario("Everyone gets free delivery, without new excitement", "Assumed", "The newly offered half orders like the free half does now.",
                       lambda start, keep, week: (fading(start, keep, week),) * 2, (FREE, FREE)),
        "5a": scenario("The free offer ends, and that half orders like the paying half", "Assumed", "Taking an offer away changes nothing else. Nobody has lost it yet.", everyone_pays, (PAYS, PAYS)),
        "5b": scenario("The free offer ends, and that half orders 10% less than the paying half", "Assumed", "The 10% is our number, not the data's.", lambda start, keep, week: (1.0, 0.9), (PAYS, PAYS)),
        "6": scenario(f"The lift comes back to its 8-week average of {100 * average_lift:.1f}%", "Assumed", "Something brings the effect back. The data shows it only falling.",
                      lambda start, keep, week: (1.0, 1 + average_lift), (PAYS, FREE)),
        **{f"7 ({change:+d}%)": scenario(f"Nothing changes, but all orders {'rise' if change > 0 else 'fall'} by {abs(change)}%", "Assumed", f"The {abs(change)}% is our number, not the data's.",
                                         lambda start, keep, week, size=1 + change / 100: tuple(size * s for s in now(start, keep, week)), (PAYS, FREE)) for change in (-20, -10, 10, 20)},
        "8": scenario("Mumbai's trial, 4 to 31 January 2027, everyone pays", "Measured", "January is like October and November. 8 weeks of data can't check that.", everyone_pays, (PAYS, PAYS), (1,), 14, TRIAL_WEEKS),
    }


def run_scenario(s, real, people, money, made, night_customers, fits, pace):
    """The count model's forecast for one scenario, with 95% ranges from made-up histories: refit each one, forecast it, and
    compare with what then happens in it."""
    rng = np.random.default_rng(SEED + 1)
    level, start, keep, _ = fitted(real, people)
    average, spread, orders_seen = (table[list(s["fees"])] for table in money)  # [group, city] at the fee each half pays in this scenario
    cost = STORES * 7 * STORE_NIGHT_COST
    guess, truth, luck = [], [], []
    for week in range(s["first_week"], s["first_week"] + 4):
        speed = np.array(s["speed"](start, keep, week))
        guess.append(level * people * speed[:, None])
        truth.append(rng.poisson(night_customers * pace * speed[None, :, None]))
        theirs = np.stack([np.broadcast_to(x, fits[1].shape) for x in s["speed"](fits[1], fits[2], week)], 1)
        luck.append(fits[0][:, None, :] * people * theirs[..., None])
    guess, truth, luck = np.stack(guess, -1), np.stack(truth, -1), np.stack(luck, -1)  # [.., group, city, week]
    # Money: we know the average margin of an order only from the orders seen, and every future order differs from the average.
    # Halves that pay the same fee share the same average, so they also share its error.
    error = rng.standard_normal((len(truth), 2, 4))[:, list(s["fees"])] * spread / np.sqrt(orders_seen)
    earned = truth * (average + error)[..., None] + spread[..., None] * np.sqrt(truth) * rng.standard_normal(truth.shape)
    keep_cities = s["cities"]
    orders, off = guess.sum(0)[keep_cities], (truth - luck).sum(1)[:, keep_cities]
    margin = (guess * average[..., None]).sum(0)[keep_cities] - cost
    margin_off = (earned - luck * average[..., None]).sum(1)[:, keep_cities]
    rows = []
    for city in [*range(len(keep_cities)), None] if len(keep_cities) > 1 else [0]:
        for week in [0, 1, 2, 3, None]:
            pick = lambda x: x[..., slice(None) if city is None else slice(city, city + 1), slice(None) if week is None else slice(week, week + 1)].sum((-1, -2))
            store_nights = STORES * 7 * (len(keep_cities) if city is None else 1) * (4 if week is None else 1)
            o, (low, high) = pick(orders), middle_95(pick(off))
            m, (m_low, m_high) = pick(margin), middle_95(pick(margin_off))
            rows.append({"city": "All cities" if city is None else CITIES[keep_cities[city]], "week": "All 4 weeks" if week is None else s["weeks"][week],
                         "orders": o, "low": o + low, "high": o + high, "per_store_night": o / store_nights, "per_low": (o + low) / store_nights, "per_high": (o + high) / store_nights,
                         "needed": STORE_NIGHT_COST / ((m + store_nights * STORE_NIGHT_COST) / o), "margin": m, "margin_low": m + m_low, "margin_high": m + m_high,
                         "chance_above_zero": (m + pick(margin_off) > 0).mean()})
    return rows, orders, off


def part_2(real, people, money, break_even, count=6000):
    level, start, keep, pace = fitted(real, people)
    average_lift = (real["orders"][0, 1].sum() / people[1].sum()) / (real["orders"][0, 0].sum() / people[0].sum()) - 1
    made, night_customers = make_histories(level, start, keep, people, 8, count, np.random.default_rng(SEED), pace)
    fits = fit_counts(made, people)
    out = {"scenarios": {}, "average_lift": average_lift}
    for key, s in scenarios(average_lift).items():
        rows, orders, off = run_scenario(s, real, people, money, made, night_customers, fits, pace)
        out["scenarios"][key] = {"name": s["name"], "kind": s["kind"], "assumption": s["assumption"], "rows": rows}
    # The trial: does Mumbai average as many orders for each store and night as docs/decision.md says it needs?
    needed, their_guess = break_even["Mumbai"]["needed"], break_even["Mumbai"]["expected"]
    ours, luck = orders.sum() / (STORES * 28), off.sum((1, 2)) / (STORES * 28)
    out["trial"] = {"needed": needed, "expected": ours, "low": ours + np.quantile(luck, 0.025), "high": ours + np.quantile(luck, 0.975), "chance": (ours + luck >= needed).mean(),
                    "published_expected": their_guess, "published_chance": break_even["Mumbai"]["trial_chance"],
                    "chance_from_published_middle": (their_guess + luck >= needed).mean()}
    # When everyone pays, how far can orders fall before a city stops making money?
    out["tipping"], average, spread, seen_orders = {}, money[0, PAYS], money[1, PAYS], money[2, PAYS]
    error = np.random.default_rng(SEED + 2).standard_normal((count, 4)) * spread / np.sqrt(seen_orders)
    for c, city in enumerate(CITIES):
        ours = 1 - STORE_NIGHT_COST / average[c] / (level[c] * people[:, c].sum() / (STORES * 7))
        true = 1 - STORE_NIGHT_COST / (average[c] + error[:, c]) / (night_customers[..., c].sum(1) * pace / (STORES * 7))
        guess = 1 - STORE_NIGHT_COST / average[c] / (fits[0][:, c] * people[:, c].sum() / (STORES * 7))
        low, high = ours + middle_95(true - guess)
        out["tipping"][city] = {"fall": ours, "low": low, "high": high, "expected": level[c] * people[:, c].sum() / (STORES * 7), "needed": STORE_NIGHT_COST / average[c],
                                "chance_paying": (ours + true - guess > 0).mean()}
    # Our plan when orders rise or fall.
    out["plan_shocks"] = {}
    for change in (-20, -10, 10, 20):
        s = scenario("", "Assumed", "", lambda start, keep, week, size=1 + change / 100: (size, size), (PAYS, PAYS), (0, 1))
        out["plan_shocks"][change] = [row for row in run_scenario(s, real, people, money, made, night_customers, fits, pace)[0] if row["week"] == "All 4 weeks"]
    return out


# ---------- Is it really chance around a steady level? ----------

def chance_checks(con, real, people):
    from scipy import stats
    level, start, keep, pace = fitted(real, people)
    pays = real["orders"][0, 0]
    expected = pays.mean(1, keepdims=True)
    nights = con.execute("SELECT store_id, (night - DATE '2026-09-28') // 7 AS week, var_samp(orders) AS spread, avg(orders) AS average FROM store_nights GROUP BY ALL").df()
    days = con.execute("SELECT dayofweek(night) AS weekday, sum(orders) AS orders FROM store_nights GROUP BY 1 ORDER BY 1").df()
    made, _ = make_histories(level, start, keep, people, 8, 2000, np.random.default_rng(SEED), pace)
    trend = stats.linregress(range(8), pays.sum(0))
    return {"steady_p": stats.chi2.sf(((pays - expected) ** 2 / expected).sum(), 28), "trend_p": trend.pvalue,
            "store_night_spread": nights.spread.mean() / nights.average.mean(), "weekday_p": stats.chisquare(days.orders).pvalue, "weekday": (days.orders.min() / 8, days.orders.max() / 8),
            "new_seen": real["new"].sum((0, 1, 2)), "new_expected": made["new"].sum((1, 2)).mean(0), "night_customers": (level / pace * people).sum()}


# ---------- Writing it down ----------

BLUE, GREY, RED, PALE, INK, QUIET = "#24588F", "#B4BCC7", "#C0392B", "#C9D7E6", "#16191D", "#59616B"


def lakh(value, digits=2):
    return f"{'-' if value < 0 else ''}{abs(value) / 1e5:.{digits}f}"


def picture(name, title, note, height, body):
    text = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 {height}" font-family="Inter, Segoe UI, Arial, sans-serif" font-size="14" fill="{INK}">'
            f'<title>{title}</title><rect width="900" height="{height}" fill="#FFFFFF"/><text x="32" y="44" font-size="22" font-weight="600">{title}</text>'
            f'<text x="32" y="70" fill="{QUIET}">{note}</text>{"".join(body)}</svg>\n')
    Path(f"docs/images/forecast_lab_{name}.svg").write_text(text, encoding="utf-8")


def words(x, y, text, anchor="start", colour=INK, weight=400, size=14):
    return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" fill="{colour}" font-weight="{weight}" font-size="{size}">{text}</text>'


def stroke(x1, y1, x2, y2, colour=QUIET, width=1, dash=""):
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{colour}" stroke-width="{width}" stroke-dasharray="{dash}" stroke-linecap="round"/>'


def pictures(real, one, two):
    # 1. The methods.
    at = lambda miss: 270 + 580 * miss / 8
    body = [f'<rect x="{at(0):.1f}" y="100" width="{at(one["best_possible"]) - at(0):.1f}" height="352" fill="#F1F4F8"/>', words(at(0) + 12, 122, "Out of reach: even a perfect", colour=QUIET, size=13), words(at(0) + 12, 140, "method misses by this much", colour=QUIET, size=13)]
    for i, (name, m) in enumerate(sorted(one["methods"].items(), key=lambda item: item[1]["miss"])):
        y, ours = 176 + 34 * i, name == SIMPLE
        body += [words(250, y + 5, name, "end", weight=600 if ours else 400), stroke(at(0), y, at(m["miss"]), y, BLUE if ours else GREY, 3),
                 f'<circle cx="{at(m["miss"]):.1f}" cy="{y}" r="8" fill="{BLUE if ours else GREY}"/>', words(at(m["miss"]) + 16, y + 5, f'{m["miss"]:.1f}%', weight=600)]
    picture("methods", "No method beats the simple one by more than luck",
            f'Average miss for each city and week, in 14 tests. A lead must pass {one["lucky_gap"]:.1f} points to be more than luck.', 470, body)

    # 2. The range.
    totals, (middle, low, high) = real["orders"].sum((0, 1, 2)), one["simple"]["total"]
    x, y = lambda week: 90 + 68 * (week - 1), lambda orders: 420 - (orders - 3000) * 300 / 1100
    body = [stroke(80, y(v), 860, y(v), "#E3E7EC") + words(70, y(v) + 5, f"{v:,}", "end", QUIET) for v in (3000, 3250, 3500, 3750, 4000)]
    edge = [(x(9 + i), y(v)) for i, v in enumerate(high)] + [(x(9 + i), y(v)) for i, v in reversed(list(enumerate(low)))]
    old = one["published_range"]["total"] / 100
    body += [f'<polygon points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in edge)}" fill="{PALE}"/>',
             f'<rect x="{x(9):.1f}" y="{y(middle[0] * (1 + old)):.1f}" width="{x(12) - x(9):.1f}" height="{y(middle[0] * (1 - old)) - y(middle[0] * (1 + old)):.1f}" fill="none" stroke="{QUIET}" stroke-width="1.5" stroke-dasharray="4 4"/>',
             f'<polyline points="{" ".join(f"{x(i + 1):.1f},{y(v):.1f}" for i, v in enumerate(totals))}" fill="none" stroke="{BLUE}" stroke-width="3"/>',
             *[f'<circle cx="{x(i + 1):.1f}" cy="{y(v):.1f}" r="5" fill="{BLUE}"/>' for i, v in enumerate(totals)], stroke(x(9), y(middle[0]), x(12), y(middle[0]), BLUE, 3, "2 8"),
             *[words(x(i), 446, str(i), "middle", QUIET) for i in range(1, 13)], words(x(4.5), 468, "Week since launch", "middle", QUIET), words(x(10.5), 468, "Next 4 weeks", "middle", QUIET),
             words(x(10.5), y(middle[0] * (1 + old)) - 40, "First range, dashed", "middle", QUIET, size=13), words(x(10.5), y(low.min()) + 24, "New range", "middle", BLUE, 600, 13)]
    picture("range", f"Same forecast, wider range: {one['now']['All cities'][0]:,} to {one['now']['All cities'][1]:,} orders a week",
            f'The first range would hold the answer {100 * one["published_holds"]["total"]:.0f}% of the time. The scale starts at 3,000.', 490, body)

    # 3. The best scenario: our plan.
    rows = {r["city"]: r for r in two["scenarios"]["3"]["rows"] if r["week"] == "All 4 weeks"}
    at = lambda value: 250 + 470 * (value / 1e5 + 0.2) / 0.8
    body = [stroke(at(0), 104, at(0), 268, INK, 1.5), words(at(0), 96, "0", "middle", QUIET)]
    for i, (city, name) in enumerate((("Bengaluru", "Bengaluru"), ("Mumbai", "Mumbai"), ("All cities", "Both together"))):
        r, y = rows[city], 136 + 50 * i
        body += [words(226, y + 5, name, "end", weight=600 if city == "All cities" else 400, size=15), stroke(at(r["margin_low"]), y, at(r["margin_high"]), y, PALE, 12),
                 f'<circle cx="{at(r["margin"]):.1f}" cy="{y}" r="9" fill="{BLUE}"/>', words(868, y + 5, f"\u20b9{lakh(r['margin'])} lakh", "end", BLUE, 600, 15)]
    picture("plan", f"Our plan makes about \u20b9{lakh(rows['All cities']['margin'])} lakh in 4 weeks, nearly all in Bengaluru",
            "Bengaluru and Mumbai, everyone pays \u20b925. Night margin after store costs, 23 November to 20 December 2026. The bar is the 95% range.", 290, body)


def write_json(one, two):
    def tidy(row):
        return {"city": row["city"], "week": row["week"], **{new: round(float(row[old]), digits) for new, old, digits in (
            ("orders", "orders", 1), ("low", "low", 1), ("high", "high", 1), ("per_store_night", "per_store_night", 2), ("needed", "needed", 2),
            ("margin", "margin", 0), ("margin_low", "margin_low", 0), ("margin_high", "margin_high", 0))}}
    simple = one["simple"]
    rows = [{"city": CITIES[c], "week": WEEKS[w], "orders": simple["city"][0][c, w], "low": simple["city"][1][c, w], "high": simple["city"][2][c, w]} for c in range(4) for w in range(4)]
    rows += [{"city": "All cities", "week": WEEKS[w], "orders": simple["total"][0][w], "low": simple["total"][1][w], "high": simple["total"][2][w]} for w in range(4)]
    rows += [{"city": CITIES[c], "week": "All 4 weeks", "orders": simple["city sum"][0][c], "low": simple["city sum"][1][c], "high": simple["city sum"][2][c]} for c in range(4)]
    rows += [{"city": "All cities", "week": "All 4 weeks", "orders": simple["sum"][0], "low": simple["sum"][1], "high": simple["sum"][2]}]
    plain = lambda d: {k: round(float(v), 4) for k, v in d.items()}
    data = {"about": "Written by analysis/forecast_lab.py. Ranges are 95%. Margins are in rupees, after store cost. The scenarios use the count model.",
            "simple_method": {"name": SIMPLE, "rows": [{k: round(float(v), 1) if not isinstance(v, str) else v for k, v in row.items()} for row in rows]},
            "scenarios": [{"id": key, "name": s["name"], "kind": s["kind"], "assumption": s["assumption"], "rows": [tidy(row) for row in s["rows"]]} for key, s in two["scenarios"].items()],
            "trial": plain(two["trial"]), "fall_before_a_loss": {city: plain(v) for city, v in two["tipping"].items()},
            "plan_if_orders_change": {f"{change:+d}%": [tidy(row) for row in rows] for change, rows in two["plan_shocks"].items()}}
    Path("app/data/forecast_scenarios.json").write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")


def write_page(one, two, checks):
    simple, m, now = one["simple"], one["methods"], one["now"]
    all_4 = lambda key, city="All cities": next(r for r in two["scenarios"][key]["rows"] if r["city"] == city and r["week"] == "All 4 weeks")
    plan, trial, tip = all_4("3"), two["trial"], two["tipping"]
    room = m[SIMPLE]["miss"] - one["best_possible"]
    others = [all_4(key)["margin"] for key in two["scenarios"] if key not in ("3", "8")]
    span = lambda a, b, f: f"{f(a)} to {f(b)}"
    num = lambda v: f"{v:,.0f}"

    lines = [
        "# Can the night forecast be better, and what if things change?", "", "Written by `analysis/forecast_lab.py`. Do not edit by hand. Ranges are 95%.", "",
        "## The answer", "",
        f"- **Keep the simple method.** \"{SIMPLE}\" says {simple['total'][0][0]:,.0f} night orders a week. None of the seven other methods beats it by more than luck explains.",
        f"- **Its range had to be wider.** The range we first published was {simple['total'][0][0] * (1 - one['published_range']['total'] / 100):,.0f} to {simple['total'][0][0] * (1 + one['published_range']['total'] / 100):,.0f}. "
        f"It would hold the answer about {100 * one['published_holds']['total']:.0f}% of the time, not 95%. The published range is now **{now['All cities'][0]:,} to {now['All cities'][1]:,}**.",
        f"- **The best scenario is our plan.** Bengaluru and Mumbai, with everyone paying, make Rs {lakh(plan['margin'])} lakh in 4 weeks ({span(plan['margin_low'], plan['margin_high'], lakh)}). Bengaluru brings in {lakh(all_4('3', 'Bengaluru')['margin'])} of that.",
        f"- **Mumbai's trial is close to a coin toss.** This forecast gives it a {100 * trial['chance']:.0f}% chance, and `decision.md` gives {100 * trial['published_chance']:.0f}%. We can't tell which is right before the trial.", "",
        "![Methods](images/forecast_lab_methods.svg)", "", "## The methods", "",
        "The methods and the rule for winning were fixed and committed before any new method was scored (commit `977442f`). Each method stood at the end of weeks 3 to 7 and predicted up to 4 weeks ahead: 14 predicted weeks in 4 cities.", "",
        "| Method | Average miss, each city and week | 1 week ahead | 2 | 3 | 4 | Miss, all cities | Leans | Its 95% range held, all cities | Its 95% range held, each city |", "|---|" + "---:|" * 9,
        *[f"| {'**' + k + '**' if k == SIMPLE else k} | {v['miss']:.1f}% | " + " | ".join(f"{a:.1f}%" for a in v["ahead"]) + f" | {v['total_miss']:.1f}% | {abs(v['lean']):.1f}% too {'high' if v['lean'] > 0 else 'low'} | "
          f"{round(14 * one['held'][k]['total'])} of 14 | {round(56 * one['held'][k]['city'])} of 56 |" for k, v in sorted(m.items(), key=lambda item: item[1]["miss"])], "",
        f"- **What luck can do.** In {4000:,} made-up histories, the best of seven rivals that are no better still leads by {one['lucky_gap']:.1f} points in 1 of 20. The biggest real lead is {max(one['lead'].values()):.1f} points (count model), and that method was better from only {one['better_from']['Count model']} of the 5 starting points.",
        f"- **What is possible.** Even someone who knew every rule and every night customer would miss by about {one['best_possible']:.1f}%, because the nights people pick are chance. The simple method misses by {m[SIMPLE]['miss']:.1f}%, so there are only {room:.1f} points to gain.",
        f"- **What this test can't do.** The lucky gap is bigger than those {room:.1f} points, so 8 weeks could not prove any method better, not even a perfect one. If orders follow the rules below, the count model should really be better by about {one['count_model_true_lead']:.1f} points, "
        f"yet this test would show it only {100 * one['count_model_proved']:.0f}% of the time. Judged as the only rival, it would still need a lead of {one['count_model_own_gap']:.1f}.",
        f"- **The simple method was a bit lucky.** In histories like ours it misses by {one['expected'][SIMPLE]:.1f}% on average. The published {one['published_score'][SIMPLE]:.1f}% comes from 10 of these 14 tests and leaves out its worst start, week 3.", "",
        "## The range", "", "![Range](images/forecast_lab_range.svg)", "",
        "\"Same as last week\" copies one week, so it copies that week's luck too, and then the next week brings its own. A range must cover both.", "",
        "| | " + " | ".join(CITIES) + " | All cities |", "|---|" + "---:|" * 5,
        f"| Forecast, orders a week | " + " | ".join(num(v) for v in simple["city"][0][:, 0]) + f" | {simple['total'][0][0]:,.0f} |",
        "| First published range | " + " | ".join(span(v * (1 - w / 100), v * (1 + w / 100), num) for v, w in zip(simple["city"][0][:, 0], one["published_range"]["city"])) + f" | {span(simple['total'][0][0] * (1 - one['published_range']['total'] / 100), simple['total'][0][0] * (1 + one['published_range']['total'] / 100), num)} |",
        "| How often that would hold | " + " | ".join(f"{100 * v:.0f}%" for v in one["published_holds"]["city"]) + f" | {100 * one['published_holds']['total']:.0f}% |",
        "| **Published now, for any of the 4 weeks** | " + " | ".join(f"**{span(*now[c], num)}**" for c in CITIES) + f" | **{span(*now['All cities'], num)}** |",
        *[f"| Exact range, {week} | " + " | ".join(span(simple["city"][1][c, w], simple["city"][2][c, w], num) for c in range(4)) + f" | {span(simple['total'][1][w], simple['total'][2][w], num)} |" for w, week in enumerate(WEEKS)],
        "| Exact range, 4 weeks added up | " + " | ".join(span(simple["city sum"][1][c], simple["city sum"][2][c], num) for c in range(4)) + f" | {span(simple['sum'][1], simple['sum'][2], num)} |", "",
        f"The rule behind the first range was not wrong, but it learned from 10 overlapping tests. By luck they went well: the same rule gives a range this narrow in only {100 * one['rule_this_narrow']:.0f}% of histories. The new range leans down a little, because the last of the free-delivery effect is still fading.", "",
        "The new range is on page 9 of `report/report.pdf` (chart and table), on the forecast tile of the dashboard's first page, in `habit_and_forecast.md` and in `app/data/results.json`. The forecast itself did not change.", "",
        "## The best scenario: our plan", "", "![Our plan](images/forecast_lab_plan.svg)", "",
        "Only Bengaluru and Mumbai stay open at night, and everyone pays Rs 25. 23 November to 20 December 2026. Orders are for an average week, and margin is for all 4 weeks, in lakh rupees after Rs 2,300 for each store and night.", "",
        "| City | Orders a week | Orders per store each night | Needed to pay for the store | Margin, Rs lakh |", "|---|---:|---:|---:|---:|",
        *[f"| {name} | {r['orders'] / 4:,.0f} ({span(r['low'] / 4, r['high'] / 4, num)}) | {r['per_store_night']:.1f} | {r['needed']:.1f} | {lakh(r['margin'])} ({span(r['margin_low'], r['margin_high'], lakh)}) |"
          for name, r in (("Bengaluru", all_4("3", "Bengaluru")), ("Mumbai", all_4("3", "Mumbai")), ("**Both together**", plan))], "",
        f"- **Why it is the best:** every other version we tried loses money, from Rs {lakh(-max(others))} to {lakh(-min(others))} lakh in the same 4 weeks. They are in `app/data/forecast_scenarios.json`.",
        f"- **Bengaluru carries it.** Alone it would do almost as well. It can lose {100 * tip['Bengaluru']['fall']:.0f}% of its orders before it stops making money ({100 * tip['Bengaluru']['low']:.0f}% to {100 * tip['Bengaluru']['high']:.0f}%). Mumbai has no room at all: {100 * tip['Mumbai']['fall']:.1f}%.",
        "- **What we measured:** what people do when they pay, from the half that always paid.",
        "- **The assumption that matters most:** the free half orders like the paying half once it has to pay, and pausing a city saves its whole store cost.",
        f"- The plan is worked out with the count model, because \"{SIMPLE}\" can't say what paying customers would do.", "",
        "### Mumbai's trial, 4 to 31 January 2027", "",
        f"Mumbai needs {trial['needed']:.1f} orders per store each night. This forecast expects {trial['expected']:.1f} ({trial['low']:.1f} to {trial['high']:.1f}), a {100 * trial['chance']:.0f}% chance. `decision.md` expects {trial['published_expected']:.1f}, a {100 * trial['published_chance']:.0f}% chance.", "",
        f"The two differ by half an order a night. `decision.md` uses only Mumbai's paying half. This forecast also learns from the free half, after taking out the free-delivery effect. It assumes that effect is the same in every city. If it was really stronger in Mumbai, which the data can neither show nor rule out, the lower number is the better one: with {trial['published_expected']:.1f} as the middle, this forecast would say {100 * trial['chance_from_published_middle']:.0f}%. So we can't tell, and that is the reason to run the trial.", "",
        "## Why we think orders are chance around a steady level", "",
        f"- The paying group's weekly orders in each city move no more than chance would move them (p = {checks['steady_p']:.2f}), with no clear trend (p = {checks['trend_p']:.2f}).",
        f"- One store's orders from night to night spread {checks['store_night_spread']:.2f} times as much as pure chance would (1 is exactly chance). Weekdays don't differ (p = {checks['weekday_p']:.2f}).",
        f"- First-time night customers fell every week, but that is not a warning. About {round(checks['night_customers'], -2):,.0f} night customers who each order at a steady pace would give the same fall while orders stay level:", "",
        "| Week | " + " | ".join(str(w) for w in range(1, 9)) + " |", "|---|" + "---:|" * 8,
        "| First-time night customers | " + " | ".join(num(v) for v in checks["new_seen"]) + " |", "| Expected from a steady pace | " + " | ".join(num(v) for v in checks["new_expected"]) + " |", "",
        "## What could make this wrong", "",
        "- **8 weeks can't show everything.** Festivals, weather, winter and new competitors are not in the forecast, because the data can't separate them. A range for \"nothing unusual happens\" does not cover them.",
        f"- **The ranges trust the steady-level rules.** In the 14 real tests, the simple method's range held {round(14 * one['held'][SIMPLE]['total'])} times and the count model's {round(14 * one['held']['Count model']['total'])} times. All the misses are the same busy week, 2 to 8 November. The tests are few and overlap, so we can't tell if the ranges are a little too narrow.",
        f"- **The count model may lean low.** In the real tests it guessed {abs(m['Count model']['lean']):.1f}% too few orders on average. If that goes on, our plan will turn out slightly better than shown here, and Mumbai's chance higher.",
        "- **Nobody has lost the free offer.** Our plan and the trial both trust that people who start paying act like people who always paid.",
        "- **January is far away.** The trial starts 6 weeks after the data ends.",
        "- **Pausing a city may not save the full Rs 2,300** for each store and night. Our plan's result depends on it.",
        "- **Margins follow the cost sheet:** 22% of each discount, and no refunds. `decision.md` shows how much higher costs change the picture.", "",
        "## How the ranges are made", "",
        f"We make {4000:,} to {6000:,} histories that follow the same rules as the real one: a steady level in each city, one fade of the free-delivery effect, and two kinds of luck (how many night customers land in each half, and which nights they pick). "
        "The method then forecasts each of them, and we measure how far off it is. The range covers 95% of those misses. The random numbers start from a fixed seed, so every run gives the same result.", ""]
    Path("docs/forecast_lab.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    import decision
    con = duckdb.connect("data/zippto.duckdb", read_only=True)
    real, people = load(con)
    money, break_even, checks = load_money(con), decision.run(con)["break_even"], chance_checks(con, real, people)
    con.close()
    one = part_1(real, people)
    two = part_2(real, people, money, break_even)
    pictures(real, one, two)
    write_json(one, two)
    write_page(one, two, checks)
    print(f"Winners over \"{SIMPLE}\": {', '.join(one['winners']) or 'none'}. Wrote docs/forecast_lab.md, 3 pictures and app/data/forecast_scenarios.json.")


if __name__ == "__main__":
    main()
