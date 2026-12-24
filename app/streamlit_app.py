"""Zippto at night: the public dashboard. Run with: streamlit run app/streamlit_app.py"""
import json
from datetime import timedelta

import duckdb
import streamlit as st

import ask
import bars
import bento
import cards
import charts
import metrics
import navigation
import opening
from charts import rupees

AI_LIMIT_PER_VISIT = 5
AI_LIMIT_TOTAL = 200  # until the app restarts, across all visitors

st.set_page_config(page_title="Zippto at night", layout="wide", initial_sidebar_state="collapsed")
dashboard = opening.show()  # first, so the question is on screen while everything else loads


def data_version():
    """Changes when any data file changes, so an update never mixes new code with old data."""
    return max(file.stat().st_mtime_ns for file in metrics.DATA.iterdir())


@st.cache_resource(max_entries=1)
def load_database(version):
    return metrics.connect()


@st.cache_resource(max_entries=1)
def load_chat_database(version):
    return ask.locked_copy()


@st.cache_data(max_entries=1)
def load_results(version):
    return json.loads((metrics.DATA / "results.json").read_text(encoding="utf-8"))


def database():
    return load_database(data_version())


def chat_database():
    return load_chat_database(data_version())


@st.cache_resource
def ai_usage():
    return {"count": 0}


def panel(title, fig, note=None):
    """A chart in a card. The title says what the chart shows."""
    with st.container(border=True, height="stretch"):
        st.subheader(title)
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        if note:
            st.caption(note)


def lakh(value):
    return f"{rupees(value / 1e5, 2)} lakh"


# ---------- The answer ----------

VERDICTS = [("Bengaluru", "Keep", "good"), ("Mumbai", "4-week trial", ""),
            ("Gurugram", "Pause", "bad"), ("Hyderabad", "Pause", "bad")]
# (cost of a refund, share of a discount Zippto pays) -> the view worked out in analysis/decision.py
COST_VIEWS = {("Nothing", "22%"): "Official", ("22%", "22%"): "Refunds cost 22%", ("All of it", "22%"): "Refunds cost 100%",
              ("Nothing", "All of it"): "Zippto pays all discounts", ("22%", "All of it"): "All discounts, refunds cost 22%",
              ("All of it", "All of it"): "All discounts, refunds cost 100%"}


REFUND_MEANS = {"Nothing": "This is the cost sheet's rule. It leaves refunds out.",
                "22%": "Zippto gives back only the 22% of the sale it keeps.",
                "All of it": "Zippto pays the customer back in full, out of its own money."}
DISCOUNT_MEANS = {"22%": "This is the cost sheet's rule. It counts 22% of each discount.",
                  "All of it": "Zippto pays for the whole discount itself."}


FINDINGS = ["Charging everyone and pausing two cities turns the loss into a small gain",
            "On these costs, Bengaluru still gains but Mumbai drags the pair towards zero",
            "On these costs, even Bengaluru alone only about breaks even",
            "On these costs, every version of night delivery loses money"]


def show_means(means, chosen, view, options):
    """What a choice means. The two costs simply add up, so it can also say what it takes off our plan by itself."""
    texts = []
    for choice, meaning in means.items():
        taken = options["Official"]["C"][0] - options[view(choice)]["C"][0]
        texts.append(meaning + (f"<b>That takes {lakh(taken)} off our plan.</b>" if taken else ""))
    st.markdown(bento.turns(texts, list(means).index(chosen), "means"), unsafe_allow_html=True)


@st.fragment  # a click here redraws only this tile, so the bars start moving at once
def what_if(d):
    """What the result becomes if refunds and discounts cost Zippto more than its cost sheet says."""
    options = d["options"]
    sheet = options["Official"]
    # Read the choices first, so everything is drawn once and in order. Filling gaps later made the tile jump.
    refund_cost, discount_cost = st.session_state.get("refund_cost", "Nothing"), st.session_state.get("discount_cost", "22%")
    o = options[COST_VIEWS[refund_cost, discount_cost]]
    finding = 0 if o["C"][1] > 0 else 1 if o["Bengaluru only"][1] > 0 else 2 if o["Bengaluru only"][2] > 0 else 3
    st.markdown(f'<div class="tile-title" role="heading" aria-level="3">What if refunds and discounts cost Zippto more?</div>{bento.turns(FINDINGS, finding, "finding")}', unsafe_allow_html=True)
    left, right = st.columns(2)
    with left:
        st.segmented_control("On a refund, Zippto loses", list(REFUND_MEANS), default="Nothing", required=True, key="refund_cost")
        show_means(REFUND_MEANS, refund_cost, lambda choice: COST_VIEWS[choice, "22%"], options)
    with right:
        st.segmented_control("On a discount, Zippto pays", list(DISCOUNT_MEANS), default="22%", required=True, key="discount_cost")
        show_means(DISCOUNT_MEANS, discount_cost, lambda choice: COST_VIEWS["Nothing", choice], options)
    every = [value for view in options.values() for plan in view.values() for value in plan]
    st.markdown(bento.plans([
        (name, o[plan], sheet[plan][0], plan == "C") for name, plan in (
            ("Keep as is", "A"), ("All 4 cities, all pay", "B"), ("Bengaluru + Mumbai, all pay", "C"), ("Bengaluru only, all pay", "Bengaluru only"))],
        min(every), max(every)), unsafe_allow_html=True)


def answer_page(r, night, day):
    """The bento: each tile takes a part of the 12 columns set in bento.py."""
    d, f = r["decision"], r["forecast"]
    options, refund, discount, trial = d["options"]["Official"], d["refund_limit"], d["discount_limit"], d["break_even"]
    enough = [city for city, *_ in VERDICTS if trial[city]["expected"] >= trial[city]["needed"]]
    maybe = [city for city, *_ in VERDICTS if city not in enough and trial[city]["trial_chance"] >= 0.05]
    count = ["no city", "one city", "two cities", "three cities", "all four cities"]
    with st.container(key="bento"):
        bento.hero("Only in the right cities, and only for a fee.",
                   f"Midnight-to-4 AM delivery loses money today. It can pay for itself in {count[len(enough)]}"
                   f"{', and maybe ' + count[len(enough + maybe)].split()[0] + ',' if maybe else ''} if everyone pays \u20b925.",
                   metrics.by_hour(database().cursor()),
                   f"Night orders lose {rupees(-night['margin'], 2)} each", f"Day orders earn {rupees(day['margin'], 2)} each")
        bento.gain(options["C"], options["A"][0])
        bento.lift(r["experiment"]["weekly"])
        with st.container(key="tile-what"):
            what_if(d)

        money = d["cities"]["Official"]
        lowest, highest = min(m["as_is"] for m in money.values()), max(m["high"] for m in money.values())
        advice = {
            "Bengaluru": f"Stays ahead until refunds cost {100 * refund['Bengaluru only']:.0f}% of their value.",
            "Mumbai": f"About a {100 * trial['Mumbai']['trial_chance']:.0f}% chance of passing. Pause it below {trial['Mumbai']['needed']:.1f} orders."}
        for city in ("Gurugram", "Hyderabad"):
            advice[city] = f"Pausing helps only if {100 * trial[city]['saving_needed']:.0f}% or more of the night store cost stops."
        bento.cities(
            f"If everyone pays the \u20b925 fee, {'only ' if len(enough) == 1 else ''}{' and '.join(enough) or 'no city'} get{'' if len(enough) > 1 else 's'} enough night orders",
            [bento.city(city, word, tone, trial[city]["expected"], trial[city]["needed"], money[city], lowest, highest, advice[city]) for city, word, tone in VERDICTS])

        bento.next_weeks([sum(f["weekly"][c][str(w)] for c in f["weekly"]) for w in range(1, 9)],
                         [sum(f["forecast"][c][str(w)] for c in f["forecast"]) for w in range(9, 13)], *f["range"]["All cities"])
        bento.numbers([
            ("Refunds", f"{100 * refund['Bengaluru only']:.0f}%", "", f"Above this, even Bengaluru loses money. With Mumbai, {100 * refund['C']:.0f}%."),
            ("Discounts", f"{100 * discount['Bengaluru only']:.0f}%", "", f"Above this, even Bengaluru loses money. With Mumbai, {100 * discount['C']:.0f}%."),
            ("Mumbai's trial", f"{trial['Mumbai']['needed']:.1f}", "a night", "Fewer orders than this from 4 to 31 January 2027, and we pause it."),
            ("Store costs", f"{100 * max(trial[c]['saving_needed'] for c in ('Gurugram', 'Hyderabad')):.0f}%", "", "Must really stop when a city pauses, or pausing doesn't pay.")])
        bento.footnotes(
            "One square is one order at one store on one night, estimated from customers who always paid. Point at or tap a city to see its money, on the cost sheet's rule. "
            "Every result covers the same 8 weeks. We assume day orders stay the same if nights stop: they didn't fall when nights began, but no city has tested it.")
        navigation.onward("The answer")
    bento.bring_to_life()


# ---------- Explore ----------

NO_ORDERS = "No orders match these filters"
ALL_CITIES, ALL_STORES = "All cities", "All stores"
FILTER_DEFAULTS = {"period": "Since launch", "city": [], "band": [], "week": [], "group": "Everyone"}


def clear_filters():
    for key, value in FILTER_DEFAULTS.items():
        st.session_state[key] = value
    go_to()


def choose_filters(con):
    for key, value in FILTER_DEFAULTS.items():
        st.session_state.setdefault(key, value)
    with st.container(key="filters"):
        c = st.columns([1.1, 1.2, 1.1, 1.1, 1.1, 0.6], vertical_alignment="bottom")
        period = c[0].selectbox("Period", ["Since launch", "All 16 weeks"], key="period")
        since = period == "Since launch"
        cities = c[1].multiselect("City", ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"], key="city", placeholder="All cities")
        bands = c[2].multiselect("Hours", metrics.BANDS, key="band", placeholder="All hours",
                                 help="Night is 00-04. No store took orders from 04 to 06.")
        weeks = [w for (w,) in con.execute(
            f"SELECT DISTINCT week_start FROM orders {'WHERE since_launch' if since else ''} ORDER BY 1").fetchall()]
        st.session_state["week"] = [w for w in st.session_state["week"] if w in weeks]
        week = c[3].multiselect("Week starting", weeks, key="week", format_func=lambda d: d.strftime("%d %b"), placeholder="All weeks")
        group = c[4].selectbox("Experiment", ["Everyone", "Free delivery", "Control"], key="group", disabled=not since,
                               help="Groups were set at launch, so this works only for the period since launch.")
        c[5].button("Clear", key="clear", on_click=clear_filters, width="stretch")
    filters = {"city": cities, "hour_band": bands, "week_start": week}
    if since:
        filters["since_launch"] = [True]
        if group != "Everyone":
            filters["experiment_group"] = [{"Free delivery": "free_delivery", "Control": "control"}[group]]
    return filters


def metric_cards(con, filters, m):
    with st.container(key="section-metrics"):
        split = {name: metrics.headline(con, {**filters, "is_night": [flag]}) for name, flag in (("Night", True), ("Day", False))}

        def written(show):
            """A number that isn't there is a dash, so every card keeps its size."""
            return lambda value: "\u2013" if value is None or value != value else show(value)

        money = written(lambda v: f"\u20b9{v / 1e7:,.2f} crore" if v >= 1e7 else lakh(v))
        count, percent, exact = written("{:,}".format), written(lambda v: f"{v:.2f}%"), written(lambda v: rupees(v, 2))

        def lines(key, show):
            colours = {"Night": charts.LOSS if key == "margin" and (split["Night"][key] or 0) < 0 else charts.NIGHT, "Day": charts.DAY}
            return [f'<i class="key" style="background-color:{colours[name]}"></i>{name} <b class="count{" bad" if key == "margin" and (part[key] or 0) < 0 else ""}">{show(part[key])}</b>' for name, part in split.items()]

        hidden = [metrics.behind(con, filters, at_night) for at_night in (True, False)]

        def row(name, key, show):
            return (name, *(show(side[key]) for side in hidden))

        def own(name, key, show):
            return (f"={name}", *(show(side[key]) for side in split.values()))

        def pair(key, full=0):
            return cards.pair(split["Night"][key], split["Day"][key], full)

        few, share, minutes = written(lambda v: f"{v:.1f}"), written(lambda v: f"{v:.1f}%"), written(lambda v: f"{v:.1f} min")
        total, store = m["orders"], written(lambda v: rupees(v, 2) if v else "\u2013")
        loss = "bad" if (split["Night"]["margin"] or 0) < 0 else "bad off"
        cards.show([
            cards.card("Orders", count(m["orders"]), lines("orders", count), detail=[
                own("Orders", "orders", count), row("Customers", "customers", count), row("Orders per customer", "each", few),
                ("Share of all orders", *(share(100 * side["orders"] / total if total else None) for side in split.values()))], bars=pair("orders")),
            cards.card("Sales (GMV)", money(m["gmv"]), lines("gmv", money), detail=[
                own("Sales", "gmv", money), row("Zippto keeps", "kept", money), row("Share it keeps", "kept_share", share), row("Refunded", "refunded", share)], bars=pair("gmv")),
            cards.card("Average order value (AOV)", exact(m["aov"]), lines("aov", exact), detail=[
                own("Average order", "aov", exact), row("Middle order", "middle", exact), row("1 in 10 is over", "big", exact)], bars=pair("aov")),
            cards.card("Margin per order", exact(m["margin"]), lines("margin", exact), "Night loss", loss, [
                row("Zippto keeps", "kept_each", exact), row("Rider and packaging", "delivery_cost", exact), row("Night store", "store_cost", store), own("Left over", "margin", exact)], pair("margin")),
            cards.card("Repeat rate", percent(m["repeat_rate"]), lines("repeat_rate", percent), detail=[
                own("Came back", "repeat_rate", percent), row("Ordered once", "once", percent), row("5 times or more", "five", percent)], bars=pair("repeat_rate", 100)),
            cards.card("On time", percent(m["on_time"]), lines("on_time", percent), detail=[
                own("On time", "on_time", percent), ("Promise", *(f"{metrics.PROMISE[at_night]} min" for at_night in (True, False))),
                row("Average time", "minutes", minutes), row("When late, late by", "late_by", minutes)], bars=pair("on_time", 100)),
        ], "three")
        st.markdown('<div class="cards-hint">Point at or tap a card to see what is behind its number.</div>', unsafe_allow_html=True)
        with st.expander("How these are worked out"):
            st.markdown(
                "- **Margin per order:** 22% of the sale after discount, plus the delivery fee, minus rider, packaging and night store cost. Refunds are not included.\n"
                "- **Repeat rate:** customers with 2 or more orders, out of customers with at least 1, within your filters.\n"
                "- **On time:** each order against its own promise, which is 15 minutes at night and 10 by day.\n"
                "- **Zippto keeps:** 22% of the sale after discount, plus the delivery fee.\n"
                "- **Middle order:** half the orders are bigger and half are smaller. A few big orders pull the average above it.")


def go_to(city=ALL_CITIES, store=ALL_STORES):
    st.session_state["drill_city"], st.session_state["drill_store"] = city, store


def city_chosen():
    """Another city was chosen in the box. Its stores are different, so start with all of them."""
    go_to(st.session_state["drill_city"])


def store_chosen():
    """A store can be chosen straight away. Its city is then filled in."""
    store = st.session_state["drill_store"]
    if store != ALL_STORES:
        go_to(metrics.store_cities(database().cursor())[store], store)


def name_pressed(level):
    """A name in the table was pressed: go one step deeper."""
    st.session_state[f"drill_{level}"] = st.session_state[f"open_{level}"].label


def drill_table(table, first, level=None):
    """The same numbers at every step. A loss is red, and with a level each name is a button that opens it."""
    money, percent = (lambda v: rupees(v, 2)), (lambda v: f"{v:.2f}%")
    columns = {first: ("Night" if first == "date" else first, None), "orders": ("Orders", "{:,}".format), "gmv": ("Sales (GMV)", lakh if level else rupees),
               "aov": ("Order value (AOV)", money), "margin": ("Margin per order", money), "repeat_rate": ("Repeat rate", percent),
               "on_time": ("On time", percent), "night_margin": ("Night margin per order", money),
               "orders_per_night": ("Orders a night, per store", "{:.1f}".format), "total": ("Total margin", rupees)}
    shown = [c for c in columns if c in table and table[c].notna().any()]
    losses = [c for c in ("margin", "night_margin", "total") if c in shown]
    styled = table[shown].style.format({c: columns[c][1] for c in shown if columns[c][1]}, na_rep="\u2013").map(
        lambda v: f"color: {charts.LOSS}" if v < 0 else "", subset=losses)
    config = {c: st.column_config.Column(columns[c][0]) for c in shown}
    if level:
        config[first] = st.column_config.ButtonColumn(level.capitalize(), pinned=True, alignment="left", key=f"open_{level}",
                                                      on_click=name_pressed, args=(level,))
    else:
        config[first] = st.column_config.DateColumn("Date", format="ddd D MMM", pinned=True)
    st.dataframe(styled, hide_index=True, width="stretch", height=38 + 35 * min(len(table), 7), column_config=config, placeholder="\u2013")


@st.fragment  # a press here redraws only this part
def drill_down(filters):
    """All cities, then one city's stores, then one store's nights. Two boxes always show where you are, and either can be
    changed at any time. Each step keeps the filters above."""
    con = database().cursor()
    cities, every_store = metrics.places(con, filters, "city"), metrics.places(con, filters, "store_id")
    home = metrics.store_cities(con)
    city, store = st.session_state.get("drill_city"), st.session_state.get("drill_store")
    # A filter can leave out the place that is open. Then step back to one that is still there.
    city = city if city in set(cities.place) else None
    stores = every_store[every_store.place.map(home) == city] if city else every_store
    store = store if city and store in set(stores.place) else None
    here = {**filters, **({"city": [city]} if city else {}), **({"store_id": [store]} if store else {})}

    go_to(city or ALL_CITIES, store or ALL_STORES)
    with st.container(key="drill-path", horizontal=True, vertical_alignment="center"):
        st.selectbox("City to look at", [ALL_CITIES, *sorted(cities.place)], key="drill_city", label_visibility="collapsed", on_change=city_chosen)
        st.selectbox("Store to look at", [ALL_STORES, *sorted(stores.place)], key="drill_store", label_visibility="collapsed", on_change=store_chosen)

    at_night = True
    dates = metrics.dates(con, here)
    if not len(dates) and len(cities):
        at_night, dates = False, metrics.dates(con, here, at_night=False)
    when = "night" if at_night else "day"
    lost, name = int((dates.total < 0).sum()), store or city or "All stores together"
    title = (NO_ORDERS if not len(dates) else f"{name} lost money on {lost} of {len(dates)} nights" if at_night
             else f"{name} made money on {len(dates) - lost} of {len(dates)} days")
    first, launch, days = metrics.calendar(con)
    shown = {day for day in (first + timedelta(days=n) for n in range(days))
             if (day >= launch or not at_night and not filters.get("since_launch"))
             and (not filters["week_start"] or day - timedelta(days=day.weekday()) in filters["week_start"])}
    hint = (f"{'' if at_night else 'There are no night orders here, so these are its days. '}Repeat rate is left out, because one {when} is too short to come back." if store
            else "Press a store to open it. Repeat rate here means coming back to the same store, so it is lower than the city's." if city
            else "Press a city to see its stores.")
    chart = bars.dates(dates, first, days, shown, at_night, title)
    st.markdown(bars.tile(title, f'<div class="tile-note">Margin for each {when}, after every cost.</div>{chart}', hint), unsafe_allow_html=True)
    if store:
        drill_table(dates, "date")
    elif len(cities):
        drill_table(stores if city else cities, "place", "store" if city else "city")
    st.caption("A store costs \u20b92,300 a night, shared equally by that night's orders. If your filters leave "
               "some orders out, their share of the cost is left out too.")


@st.fragment  # a filter redraws only this page. Every part stays in its place, so it can move instead of jump
def explore_page():
    with st.container(key="explore"):
        con = database().cursor()
        filters = choose_filters(con)
        m = metrics.headline(con, filters)
        metric_cards(con, filters, m)

        split = {k: v for k, v in con.execute(
            f"SELECT is_night, avg(margin) FROM orders WHERE {metrics.where(filters)[0]} GROUP BY is_night",
            metrics.where(filters)[1]).fetchall()}
        earns = "; ".join(f"{name} orders {'lose' if split[k] < 0 else 'earn'} {rupees(abs(split[k]), 2)} each"
                          for k, name in ((True, "night"), (False, "day")) if k in split)
        parts = metrics.night_parts(con, filters)
        left, right = st.columns(2)
        with left.container(border=True, height="stretch"):
            title = earns[:1].upper() + earns[1:] or f"{NO_ORDERS}. Remove one, or press Clear."
            st.markdown(bars.tile(title, bars.bands(metrics.by(con, filters, "hour_band"), filters["hour_band"], title),
                                  "Margin per order by hour of the day."), unsafe_allow_html=True)
        with right.container(border=True, height="stretch"):
            title = ("No night orders match these filters" if parts[0][1] is None
                     else f"The store takes {rupees(-parts[3][1])} of the {rupees(parts[0][1])} a night order brings in")
            st.markdown(bars.tile(title, bars.bridge(parts, title), "Net revenue is 22% of the sale after discount, plus the delivery fee."), unsafe_allow_html=True)

        weekly = metrics.by(con, filters, "week_start")
        share = 100 * weekly[weekly.is_night].orders.sum() / m["orders"] if m["orders"] else None
        title = (NO_ORDERS if share is None else f"Nights are {share:.0f}% of these orders" if 0 < share < 100
                 else "Only night orders are selected" if share else "Only day orders are selected")
        first, launch, days = metrics.calendar(con)
        every = [first + timedelta(days=n) for n in range(0, days, 7)]
        shown = [week for week in every if (week >= launch or not filters.get("since_launch")) and (not filters["week_start"] or week in filters["week_start"])]
        with st.container(border=True):
            st.markdown(bars.tile(title, bars.weeks(weekly, every, shown, title), "Orders in each week, by the day it starts."), unsafe_allow_html=True)
        with st.container(key="section-drill"):
            drill_down(filters)


# ---------- Experiment ----------

def experiment_page(r):
    x = r["experiment"]
    st.write("When nights launched, a random half of customers paid no night delivery fee. The other half paid \u20b925. "
             "Because chance chose the groups, any clear difference very likely comes from the offer.")

    def result(label, key, scale, digits, unit=""):
        v = x[key]
        clear = v["low"] > 0 or v["high"] < 0
        word, tone = ("No clear change", "") if not clear else ("Up", "good") if v["diff"] > 0 else ("Down", "bad")
        show = lambda n: f"{unit}{scale * n:,.{digits}f}"
        gap = scale * v["diff"]
        return cards.card(label, f"{'+' if gap > 0 else chr(0x2212)}{unit}{abs(gap):,.{digits}f}",
                          [f"Free <b>{show(v['free'])}</b>", f"Control <b>{show(v['control'])}</b>"], word, tone)

    cards.show([
        result("Tried nights, %", "conversion", 100, 2),
        result("Night orders each", "frequency", 1, 3),
        result("Night margin each", "margin", 1, 2, "\u20b9"),
        result("Day orders each", "day_orders", 1, 3)], "four")
    left, right = st.columns([1.5, 1])
    with left:
        panel("The lift in night orders was gone by week 8", charts.lift_by_week(x["weekly"]),
              "Extra night orders per person compared with the control group. Bars show the 95% range.")
    with right.container(border=True, height="stretch"):
        st.subheader("No sign of a habit")
        st.markdown(
            f"- **Same buyers, more orders.** Orders per night buyer rose from {x['per_buyer']['control']:.2f} to {x['per_buyer']['free']:.2f}. "
            "The share of people who tried nights did not clearly change.\n"
            f"- **It earned less.** Each person offered it brought in {rupees(-x['margin']['diff'], 2)} less, before store cost.\n"
            f"- **Early buyers didn't stay longer.** Of people who ordered in the first 2 weeks, {100 * x['still_in_week_8']['free']:.0f}% of the "
            f"free group ordered in week 8, against {100 * x['still_in_week_8']['control']:.0f}% of the control group. That gap could be chance.\n"
            "- **Days did not clearly rise.** A wider habit should show up there too.\n"
            "- **Not proven either way.** Nobody has lost the offer yet. Charging everyone will be the real test.")
    with st.expander("See all the numbers"):
        names = {"conversion": ("Ordered at night at least once, %", 100, 2), "frequency": ("Night orders per person", 1, 4),
                 "aov": ("Night order value, \u20b9", 1, 2), "margin": ("Night margin per person before store cost, \u20b9", 1, 2),
                 "day_orders": ("Day orders per person", 1, 3)}
        st.table([{"Result": n, "Free delivery": f"{s * x[k]['free']:,.{d}f}", "Control": f"{s * x[k]['control']:,.{d}f}",
                   "95% range of the difference": f"{s * x[k]['low']:,.{d}f} to {s * x[k]['high']:,.{d}f}"}
                  for k, (n, s, d) in names.items()])
        st.caption("If the range includes zero, the data can't tell the two groups apart.")


# ---------- Ask the data ----------

def secret_key():
    try:
        return st.secrets.get("ANTHROPIC_API_KEY")
    except FileNotFoundError:
        return None


def use_example(text):
    st.session_state.question = text


def ask_page():
    st.write("Type a question about the orders, or start with one of these. Every answer shows the query behind it.")
    for column, example in zip(st.columns(2) + st.columns(2), ask.EXAMPLES):
        column.button(example, width="stretch", on_click=use_example, args=(example,))
    question = st.text_input("Your question", key="question", max_chars=300, placeholder="For example: refund rate by city")
    if not question.strip():
        return

    query, reason = ask.match(question)
    sql, title = (query.sql, query.title) if query else (None, None)
    key = secret_key()
    if not query and key:
        # Remember answers, so moving around the page doesn't pay for the same question twice.
        answers = st.session_state.setdefault("ai_answers", {})
        if question not in answers:
            if len(answers) >= AI_LIMIT_PER_VISIT or ai_usage()["count"] >= AI_LIMIT_TOTAL:
                st.info("The AI question limit has been reached. The example questions still work.")
                return
            ai_usage()["count"] += 1
            with st.spinner("Writing a query"):
                answers[question] = ask.ask_claude(question, key)
        sql, reason = answers[question]
        title = "Query written by AI, so check it before relying on it"
    if not sql:
        st.info(f"I can't answer that. {reason} Try asking about orders, sales, margin, refunds, "
                "on-time delivery, repeat customers or the experiment.")
        return
    try:
        table = ask.run_select(chat_database(), sql)
    except (ValueError, duckdb.Error) as error:
        st.info(f"That query could not be run. {error}")
        return
    with st.container(border=True):
        st.subheader(title)
        names = {c: c.replace("_", " ").replace(" pct", ", %").capitalize().replace("Gmv", "GMV") for c in table.columns}
        st.dataframe(table.rename(columns=names), hide_index=True)
        with st.expander("See the query"):
            st.code(sql, language="sql", wrap_lines=True)
        st.caption("Covers orders since launch, 28 September to 22 November 2026, unless the query says otherwise.")


r = load_results(data_version())
night = metrics.headline(database().cursor(), {"since_launch": [True], "is_night": [True]})
day = metrics.headline(database().cursor(), {"since_launch": [True], "is_night": [False]})
with dashboard:
    st.markdown(cards.STYLE + bento.STYLE + bars.STYLE + '<div class="bar-style"></div>', unsafe_allow_html=True)
    answer, explore, experiment, ask_data = navigation.pages()
    with answer:
        answer_page(r, night, day)
    with explore:
        explore_page()
        navigation.onward("Explore")
    with experiment:
        experiment_page(r)
        navigation.onward("Experiment")
    with ask_data:
        with st.container(key="section-ask"):
            ask_page()
        navigation.onward("Ask the data")
