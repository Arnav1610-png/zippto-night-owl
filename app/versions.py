"""The Experiment page: our own experiment, next to the version a visitor describes.

A version is counted from the same people as the original, in the same way as analysis/experiment.py. Everyone in the chosen
group counts, including people who never ordered at night. Our original is always drawn, in grey behind the visitor's blue.
"""
from math import exp, sqrt

from charts import rupees

WHOLE = ("all 8 weeks", "all cities", "all customers", "half")
WEEKS = {"all 8 weeks": (1, 8), "week 1 only": (1, 1), **{f"weeks 1 to {n}": (1, n) for n in range(2, 8)},
         **{f"weeks {n} to 8": (n, 8) for n in range(2, 8)}, "week 8 only": (8, 8)}
CITIES = ["all cities", "Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
# label: (condition on the orders before launch, how the sentence says it)
CUSTOMERS = {"all customers": ("TRUE", ""), "0 orders before launch": ("earlier = 0", "people with no orders before launch"),
             "1-2 orders before launch": ("earlier BETWEEN 1 AND 2", "people with 1-2 orders before launch"),
             "3-5 orders before launch": ("earlier BETWEEN 3 AND 5", "people with 3-5 orders before launch"),
             "6+ orders before launch": ("earlier >= 6", "people with 6+ orders before launch")}
SHARES = {**{f"{n}%": n / 100 for n in (10, 20, 30, 40)}, "half": 0.5, **{f"{n}%": n / 100 for n in (60, 70, 80, 90)}}
MEASURES = [("nights", "Night orders", lambda v: f"{v:.3f}"), ("money", "Money from nights", lambda v: rupees(v, 2)),
            ("tried", "People who tried nights", lambda v: f"{100 * v:.2f}%"), ("days", "Day orders", lambda v: f"{v:.3f}")]
Z95 = 1.96


def _against(free, paid, free_people, paid_people):
    """Free against paid. Each side is (average, variance). The ranges are worked out as in analysis/experiment.py."""
    (a, var_a), (b, var_b) = free, paid
    error = sqrt(var_a / free_people + var_b / paid_people)
    result = {"free": a, "paid": b, "diff": a - b, "diff_low": a - b - Z95 * error, "diff_high": a - b + Z95 * error}
    if a > 0 and b > 0:
        spread = sqrt(var_a / free_people / a ** 2 + var_b / paid_people / b ** 2)
        return {**result, "lift": 100 * (a / b - 1), "low": 100 * (a / b * exp(-Z95 * spread) - 1), "high": 100 * (a / b * exp(Z95 * spread) - 1)}
    return {**result, "lift": 0.0, "low": -100.0, "high": 100.0}


def count(con, weeks="all 8 weeks", city="all cities", customers="all customers", share="half"):
    """One version of the experiment. The share changes no average: it only says how sure we would be, and what it would cost."""
    start, end = WEEKS[weeks]
    people = """WITH earlier AS (SELECT customer, count(*) AS n FROM orders WHERE NOT since_launch GROUP BY customer),
        chosen AS (SELECT customer, experiment_group, coalesce(n, 0) AS earlier FROM people LEFT JOIN earlier USING (customer) WHERE ? IN ('all cities', city)),
        everyone AS (SELECT customer, experiment_group FROM chosen WHERE """ + CUSTOMERS[customers][0] + ")"
    week = "date_diff('day', DATE '2026-09-28', order_date) // 7 + 1"
    totals = {group: values for group, *values in con.execute(people + f""",
        during AS (SELECT customer, count(*) FILTER (WHERE is_night) AS nights, sum(margin + store_cost) FILTER (WHERE is_night) AS money, count(*) FILTER (WHERE NOT is_night) AS days
                   FROM orders WHERE since_launch AND {week} BETWEEN ? AND ? GROUP BY customer),
        filled AS (SELECT experiment_group, coalesce(nights, 0) AS nights, coalesce(money, 0) AS money, (coalesce(nights, 0) > 0)::INT AS tried, coalesce(days, 0) AS days
                   FROM everyone LEFT JOIN during USING (customer))
        SELECT experiment_group, count(*), {", ".join(f"avg({m}), var_samp({m})" for m, *_ in MEASURES)} FROM filled GROUP BY experiment_group""", [city, start, end]).fetchall()}
    by_week = {(group, number): (total, squares) for group, number, total, squares in con.execute(people + f""",
        weekly AS (SELECT customer, {week} AS week, count(*) AS n FROM orders WHERE since_launch AND is_night GROUP BY ALL)
        SELECT experiment_group, week, sum(n), sum(n * n) FROM everyone JOIN weekly USING (customer) GROUP BY ALL""", [city]).fetchall()}
    free, paid = totals["free_delivery"], totals["control"]
    counted = free[0] + paid[0]
    free_people, paid_people = (free[0], paid[0]) if share == "half" else (counted * SHARES[share], counted * (1 - SHARES[share]))

    def of_week(group, size, number):
        total, squares = by_week.get((group, number), (0, 0))
        return total / size, (squares - total ** 2 / size) / (size - 1)

    version = {name: _against(free[1 + 2 * i:3 + 2 * i], paid[1 + 2 * i:3 + 2 * i], free_people, paid_people) for i, (name, *_) in enumerate(MEASURES)}
    return {**version, "weeks": (start, end), "people": counted, "given_up": -version["money"]["diff"] * free_people,
            "weekly": [_against(of_week("free_delivery", free[0], n), of_week("control", paid[0], n), free_people, paid_people) for n in range(1, 9)]}


def signed(value):
    text = f"{abs(value):.1f}%"
    return text if text == "0.0%" else ("+" if value > 0 else "\u2212") + text


def between(result):
    return f"{signed(result['low'])[:-1]} to {signed(result['high'])}"


def clear(result):
    """1: clearly up. -1: clearly down. 0: the 95% range includes no change, so it could be chance."""
    return 1 if result["low"] > 0 else -1 if result["high"] < 0 else 0


def finding(version, original, choice):
    """The sentence that compares the visitor's version with ours."""
    weeks, city, customers, share = choice
    if tuple(choice) == WHOLE:
        return "Free delivery brought more night orders, but only at first."
    start, end = version["weeks"]
    ours, theirs = original["nights"]["lift"], version["nights"]["lift"]
    stopped = start == 1 and end < 8 and city == "all cities" and customers == "all customers"
    places = [CUSTOMERS[customers][1]] * (customers != "all customers") + [city] * (city != "all cities") + [weeks] * (weeks != "all 8 weeks")
    if stopped:
        where = f"If we had stopped after week {end}, "
    elif len(places) == 1:
        where = {"all 8 weeks": f"In {city}, " if city != "all cities" else f"Among {places[0]}, "}.get(weeks, f"In week {start} alone, " if start == end else f"In {weeks}, ")
    else:  # several things were changed, so name them briefly
        where = f"{', '.join(places)}: "[:1].upper() + f"{', '.join(places)}: "[1:]
    if not places and not stopped:  # only the share was changed
        return f"With {share} getting it free, we would see the same lift but be less sure of it."
    if clear(version["nights"]) == 0:
        return where + ("we couldn't have told if free delivery worked." if stopped else "free delivery made no clear difference.")
    if clear(version["nights"]) < 0:
        return where + "free delivery looks like it brought fewer night orders."
    if theirs > ours + 2:
        return where + ("free delivery would have looked better than it was." if stopped else "the lift looks bigger than in our test.")
    if theirs < ours - 2:
        return where + ("free delivery would have looked worse than it was." if stopped else "the lift was about half as big." if 0.4 <= theirs / ours <= 0.6 else "the lift looks smaller than in our test.")
    return where + ("we would have seen about the same lift." if stopped else "the lift is about the same.")


STYLE = """
<style>
.st-key-experiment {gap: 0 !important;}
[data-testid="stVerticalBlock"]:has(> [data-testid="stLayoutWrapper"] > .st-key-experiment) {padding: 0 !important; background: none !important; box-shadow: none !important;}  /* the layer st.fragment adds */
/* The sentence. Its words are plain text, and every choice in it is a white box. */
.st-key-sentence {gap: 11px !important; row-gap: 10px !important; flex-wrap: wrap !important; padding: 12px 8px 32px;} .st-key-sentence > * {width: auto !important; min-width: 0 !important; flex: 0 0 auto !important;}
.st-key-sentence [data-testid="stMarkdownContainer"] {margin-bottom: 0 !important;} .st-key-sentence .word {font-size: 1.18rem; line-height: 42px; color: var(--quiet); white-space: nowrap;}
.st-key-sentence [data-testid="stSelectbox"] > div:last-child, .st-key-sentence [data-testid="stSelectbox"] [data-baseweb="select"] > div {border-radius: 10px;}
.st-key-sentence [data-testid="stSelectbox"] {border-radius: 10px; background: #FFFFFF; box-shadow: var(--shadow); transition: box-shadow .4s;} .st-key-sentence [data-testid="stSelectbox"] div {background-color: transparent; border-color: transparent !important; cursor: pointer;}
.st-key-sentence [data-testid="stSelectbox"] input {font-weight: 600; font-size: 1.02rem; color: var(--ink); cursor: pointer; transition: color .4s;}
.st-key-exp_weeks [data-testid="stSelectbox"] {width: 158px;} .st-key-exp_city [data-testid="stSelectbox"] {width: 142px;} .st-key-exp_customers [data-testid="stSelectbox"] {width: 236px;} .st-key-exp_share [data-testid="stSelectbox"] {width: 96px;}
.st-key-sentence:has(.set-weeks) .st-key-exp_weeks [data-testid="stSelectbox"], .st-key-sentence:has(.set-city) .st-key-exp_city [data-testid="stSelectbox"], .st-key-sentence:has(.set-customers) .st-key-exp_customers [data-testid="stSelectbox"], .st-key-sentence:has(.set-share) .st-key-exp_share [data-testid="stSelectbox"] {box-shadow: 0 0 0 1.5px var(--night);}
.st-key-sentence:has(.set-weeks) .st-key-exp_weeks input, .st-key-sentence:has(.set-city) .st-key-exp_city input, .st-key-sentence:has(.set-customers) .st-key-exp_customers input, .st-key-sentence:has(.set-share) .st-key-exp_share input {color: var(--night);}
.st-key-sentence .st-key-exp_reset {margin-left: auto;} .st-key-exp_reset button p {font-weight: 600; font-size: .94rem; color: var(--night);} .st-key-exp_reset button {min-height: 42px; transition: opacity .4s;} .st-key-exp_reset button:disabled {opacity: 0;}
/* The two tiles. They never change size, so nothing around them moves. */
.exp {display: grid; grid-template-columns: 7fr 5fr; gap: 18px; margin-bottom: 1rem; --slide: .9s cubic-bezier(.45, .05, .15, 1);} .exp-tile {box-sizing: border-box; min-width: 0; height: 484px; padding: 32px 36px 26px; border-radius: 22px; background: #FFFFFF; box-shadow: var(--shadow); display: flex; flex-direction: column;}
.exp-title {min-height: 60px; max-width: 590px; font-size: 1.42rem; font-weight: 600; letter-spacing: -.02em; line-height: 1.3; color: var(--ink); text-wrap: balance;}
.exp-big {margin-top: 12px; font-size: 2.85rem; font-weight: 600; letter-spacing: -.035em; line-height: 1.12; color: var(--ink); font-variant-numeric: tabular-nums;} .exp-big .beside {margin-left: 12px; font-size: .92rem; font-weight: 400; letter-spacing: 0; color: var(--quiet);}
/* The line: one dot for each week. Our original lies in grey behind it, and the weeks left out are cut off the blue line. */
.exp-line {position: relative; z-index: 0; flex: 1; margin: 48px 0 34px;} .exp-line svg {position: absolute; inset: 0; width: 100%; height: 100%; overflow: visible;} .exp-line polyline {fill: none; stroke-width: 3px; stroke-linejoin: round; vector-effect: non-scaling-stroke;}
.exp-line .theirs {stroke: var(--night);} .exp-line .ours {stroke: #B4BCC7;} .exp-line .window {transition: clip-path var(--slide);} .exp-line .grey {transition: opacity .5s;} .exp:not(.changed) .exp-line .grey {opacity: 0;}
.exp-line .dot {position: absolute; width: 11px; height: 11px; margin: -5.5px; border-radius: 50%; background: var(--night); box-shadow: 0 0 0 2px #FFFFFF; transition: top var(--slide), opacity .4s, scale .25s;} .exp-line .dot.grey {background: #B4BCC7;} .exp-line .dot.out {opacity: 0;}
.exp-line .zero {position: absolute; left: 0; right: 0; height: 1px; background: #C9CFD7; transition: top var(--slide);}
.exp-line .end {position: absolute; transform: translate(-50%, -31px); font-size: .92rem; font-weight: 600; color: var(--ink); white-space: nowrap; font-variant-numeric: tabular-nums; transition: top var(--slide), left var(--slide), opacity .25s;} .exp-line .end.first {transform: translate(-12px, -31px);} .exp-line.reading .end, .exp-line .end.out {opacity: 0;}
.exp-line .tick {position: absolute; top: calc(100% + 12px); transform: translateX(-50%); font-size: .82rem; color: var(--quiet); white-space: nowrap; opacity: 0; transition: opacity .5s, color .5s;} .exp-line .tick.named {opacity: 1;} .exp-line .tick.edge {color: var(--night); font-weight: 600;}
.exp-line .step {position: absolute; top: -40px; bottom: -30px; cursor: default;} .exp-line .step::after {content: ""; position: absolute; z-index: -1; left: 50%; top: 40px; bottom: 30px; width: 44px; margin-left: -22px; border-radius: 8px; background: #EEF2F7; opacity: 0; transition: opacity .25s;} .exp-line .step.on::after {opacity: 1;}
.exp-line .readout {top: -44px;} .exp-line .readout i {font-style: normal;}
/* The four results. The one you point at, tap or tab to opens, and the other three give up the space, like the cities. */
.exp-rows {flex: 1; display: flex; flex-direction: column; margin-top: 8px; min-height: 0;}
.exp-row {position: relative; flex: 1 1 0; min-height: 0; overflow: hidden; outline: none; cursor: default; --open: 0; --move: .65s cubic-bezier(.35, .12, .1, 1); transition: flex-grow var(--move) 60ms, --open var(--move) 60ms;} .exp-row + .exp-row {border-top: 1px solid #EEF1F4;}
.exp-row:is(:hover, :where(.exp-rows:not(:hover)) :focus) {flex-grow: 3.1; --open: 1;} .exp-row:focus-visible {border-radius: 8px; box-shadow: inset 0 0 0 2px var(--night);}
.exp-row .main {position: absolute; left: 0; right: 0; top: calc((50% - 22px) * (1 - var(--open)) + 8px * var(--open)); height: 44px; display: grid; grid-template-columns: 178px minmax(0, 1fr) 74px; align-items: center; gap: 16px; font-size: .94rem; line-height: 1.3; color: var(--ink);}
.exp-row .word {text-align: right; color: var(--quiet); white-space: nowrap; transition: color .5s;} .exp-row .word.down {color: var(--loss);} .exp-row .word.new {color: var(--night); font-weight: 600;}
.exp-row .axis {position: relative; height: 44px;} .exp-row .axis > * {position: absolute; top: 50%; transform: translateY(-50%); transition: left var(--slide), right var(--slide), opacity .5s;}
.exp-row .was {height: 34px; border-radius: 6px; background: #DCE2E9;} .exp:not(.changed) .was {opacity: 0;} .exp-row .bar {height: 18px; border-radius: 5px; background: var(--night);} .exp-row .axis .zero {width: 1.5px; height: 44px; background: var(--ink); transform: translate(-50%, -50%);}
.exp-row .axis .reach {height: 2px; background: var(--ink); opacity: calc(2 * var(--open) - 1); transition: left var(--slide), right var(--slide);}
.exp-row .detail {position: absolute; left: 0; right: 0; top: 60px; display: grid; grid-template-columns: minmax(0, 1fr) auto auto; column-gap: 22px; font-size: .84rem; line-height: 21px; color: var(--quiet); opacity: calc(2.2 * var(--open) - .9); transform: translateY(calc(10px * (1 - var(--open)))); pointer-events: none;}
.exp-row .detail > div {display: contents;} .exp-row .detail span {white-space: nowrap;} .exp-row .detail span:not(:first-child) {text-align: right; color: var(--ink); font-variant-numeric: tabular-nums;} .exp-row .detail .head span {font-size: .78rem; line-height: 18px; color: var(--quiet) !important;} .exp-row .detail b {font-weight: 600;}
.exp:not(.changed) .detail .yours, .exp:not(.changed) .detail .head {display: none;} .exp:not(.changed) .exp-row .detail {grid-template-columns: minmax(0, 1fr) auto;}
.exp-foot {margin: 20px 8px 1rem; font-size: .84rem; line-height: 1.6; color: var(--quiet);} .exp-foot i {display: inline-block; width: 11px; height: 11px; margin: 0 8px 0 0; border-radius: 50%;} .exp-foot span {margin-right: 24px;}
@media (max-width: 1000px) {.exp {grid-template-columns: 1fr;} .exp-tile {height: 478px;}}
@media (max-width: 640px) {
  .st-key-sentence {padding: 4px 4px 22px; gap: 8px !important;} .st-key-sentence .word {font-size: 1rem; line-height: 40px;} .st-key-sentence .st-key-exp_reset {margin-left: 0;} .exp {gap: 14px;}
  .exp-tile {height: 462px; padding: 22px 18px 18px; border-radius: 18px;} .exp-title {font-size: 1.18rem; min-height: 78px;} .exp-big {font-size: 2.3rem; margin-top: 6px;} .exp-big .beside {display: block; margin-left: 0; font-size: .84rem; line-height: 1.4;}
  .exp-line {margin-top: 60px;} .exp-line .readout {top: -56px; width: max-content; max-width: 236px; white-space: normal;} .exp-line .readout i {display: none;} .exp-row .main {grid-template-columns: 104px minmax(0, 1fr) 66px; gap: 10px; font-size: .84rem;} .exp-row .detail {font-size: .78rem; column-gap: 14px;}
}
@media (prefers-reduced-motion: reduce) {.exp * {transition: none !important;}}
</style>
"""


def _line(version, original, changed):
    """The lift in night orders, week by week."""
    start, end = version["weeks"]
    ours, theirs = [w["lift"] for w in original["weekly"]], [w["lift"] for w in version["weekly"]]
    shown = ours + theirs[start - 1:end]
    low, high = min(0, *shown), max(0, *shown)
    x = lambda n: 5 + 90 * (n - 1) / 7
    y = lambda value: 100 * (high - max(low, min(high, value))) / (high - low)  # a week that was left out may lie outside the picture
    route = lambda values: " ".join(f"{x(n):.2f},{y(v):.2f}" for n, v in enumerate(values, 1))
    parts = [f'<i class="zero" style="top:{y(0):.2f}%"></i><svg viewBox="0 0 100 100" preserveAspectRatio="none" class="grey"><polyline class="bends ours" points="{route(ours)}"/></svg>',
             f'<svg viewBox="0 0 100 100" preserveAspectRatio="none" class="window" style="clip-path:inset(-20% {100 - x(end) - 1:.2f}% -20% {x(start) - 1:.2f}%)"><polyline class="bends theirs" points="{route(theirs)}"/></svg>']
    parts += [f'<i class="dot grey" style="left:{x(n):.2f}%;top:{y(v):.2f}%"></i>' for n, v in enumerate(ours, 1)]
    parts += [f'<i class="dot{"" if start <= n <= end else " out"}" style="left:{x(n):.2f}%;top:{y(v):.2f}%"></i>' for n, v in enumerate(theirs, 1)]
    parts += [f'<b class="end count first" style="left:{x(start):.2f}%;top:{y(theirs[start - 1]):.2f}%">{signed(theirs[start - 1])}</b>',
              f'<b class="end count{" out" if start == end else ""}" style="left:{x(end):.2f}%;top:{y(theirs[end - 1]):.2f}%">{signed(theirs[end - 1])}</b>']
    for n, (a, b) in enumerate(zip(original["weekly"], version["weekly"]), 1):
        edge = changed and n in (start, end)
        parts.append(f'<span class="tick{" named" if n in (1, 8) or edge else ""}{" edge" if edge else ""}" style="left:{x(n):.2f}%">{"Week 1" if n == 1 else n}</span>')
        inside = start <= n <= end
        tip = f"<b>Week {n}</b>" + (f"<b>{signed(b['lift'])}</b><span><i>95% range </i>{between(b)}</span>" if inside else "<span>left out</span>")
        tip += f"<span>original <b>{signed(a['lift'])}</b></span>" if changed else ""
        parts.append(f'<div class="step" style="left:{x(n) - 45 / 7:.2f}%;width:{90 / 7:.2f}%"><div class="tip">{tip}</div></div>')
    return f'<div class="exp-line read" role="img" tabindex="0" aria-label="Extra night orders from free delivery, week by week">{"".join(parts)}<div class="readout"></div></div>'


def _rows(version, original, changed):
    """The four results: a bar from no change, one word, and the numbers behind it."""
    lifts = [side[key]["lift"] for side in (original, version) for key, *_ in MEASURES]
    low, high = min(-12, *lifts) * 1.08, max(12, *lifts) * 1.08
    at = lambda value: 100 * (max(low, min(high, value)) - low) / (high - low)
    place = lambda a, b: f"left:{at(min(a, b)):.2f}%;right:{100 - at(max(a, b)):.2f}%"
    rows = []
    for key, name, show in MEASURES:
        ours, theirs = original[key], version[key]
        was, now = clear(ours), clear(theirs)
        if not changed:
            word, tone = {1: "Up", -1: "Down", 0: "Unclear"}[was], " down" if was < 0 else ""
        elif was == now:
            word, tone = "Same", ""
        else:
            word, tone = ("Can't tell", "") if now == 0 else ("Different", " new")
        each = "" if key == "tried" else ", each"
        lines = [("Change", signed, "lift"), ("95% range", None, None), (f"Got it free{each}", show, "free"), (f"Paid \u20b925{each}", show, "paid")]
        body = '<div class="head"><span></span><span class="yours">Yours</span><span>Original</span></div>'
        for label, write, field in lines:
            cells = [between(side) if write is None else write(side[field]) for side in (theirs, ours)]
            strong = ("<b>", "</b>") if field == "lift" else ("", "")
            body += f'<div><span>{label}</span><span class="yours">{strong[0]}{cells[0]}{strong[1]}</span><span>{strong[0]}{cells[1]}{strong[1]}</span></div>'
        if key == "money":
            cells = [f"{rupees(side['given_up'] / 1e5, 2)} lakh" for side in (version, original)]
            body += f'<div><span>Given up in all</span><span class="yours">{cells[0]}</span><span>{cells[1]}</span></div>'
        rows.append(f'<div class="exp-row" tabindex="0"><div class="main"><span>{name}</span><div class="axis"><i class="was" style="{place(0, ours["lift"])}"></i><i class="bar" style="{place(0, theirs["lift"])}"></i>'
                    f'<i class="reach" style="{place(theirs["low"], theirs["high"])}"></i><i class="zero" style="left:{at(0):.2f}%"></i></div><span class="word fades{tone}">{word}</span></div><div class="detail">{body}</div></div>')
    return "".join(rows)


def page(version, original, choice):
    """Both tiles. One finding with its line, and what free delivery changed."""
    changed = tuple(choice) != WHOLE
    beside = f"original {signed(original['nights']['lift'])}" if changed else "night orders over 8 weeks"
    return (f'<div class="exp{" changed" if changed else ""}"><div class="exp-tile"><div class="exp-title fades" role="heading" aria-level="3">{finding(version, original, choice)}</div>'
            f'<div class="exp-big"><span class="count">{signed(version["nights"]["lift"])}</span><span class="beside fades">{beside}</span></div>{_line(version, original, changed)}</div>'
            f'<div class="exp-tile"><div class="tile-title fades" role="heading" aria-level="3">{"Is the answer the same?" if changed else "What free delivery changed"}</div><div class="exp-rows">{_rows(version, original, changed)}</div></div></div>')


def notes(choice):
    """The quiet line under the tiles: (the two texts it can show, which one is on)."""
    worked_out = "The share is worked out from the same people, not observed. " if choice[3] != "half" else ""
    return ["A random half of 42,000 customers got free night delivery, and the other half paid \u20b925. Nobody has lost the free offer yet, so we can't say if it became a habit.",
            f'<span><i style="background:#B4BCC7"></i>Original</span><span><i style="background:var(--night)"></i>Yours</span>{worked_out}The more ways you cut the data, the more likely one looks special by luck.'], int(tuple(choice) != WHOLE)
