"""Zippto at night: the public dashboard. Run with: streamlit run app/streamlit_app.py"""
import json

import duckdb
import streamlit as st

import ask
import cards
import charts
import metrics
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


def answer_page(r):
    d, f = r["decision"], r["forecast"]
    refund, discount, trial = d["refund_limit"], d["discount_limit"], d["break_even"]
    enough = [city for city, *_ in VERDICTS if trial[city]["expected"] >= trial[city]["needed"]]
    with st.container(key="section-cities"):
        st.subheader(f"If everyone pays the \u20b925 fee, {'only ' if len(enough) == 1 else ''}{' and '.join(enough) or 'no city'} "
                     f"get{'' if len(enough) > 1 else 's'} enough night orders")
        money = d["cities"]["Official"]
        lowest, highest = min(m["as_is"] for m in money.values()), max(m["high"] for m in money.values())
        advice = {
            "Bengaluru": f"Stays ahead until refunds cost {100 * refund['Bengaluru only']:.0f}% of their value.",
            "Mumbai": f"About a {100 * trial['Mumbai']['trial_chance']:.0f}% chance of passing. Pause it below {trial['Mumbai']['needed']:.1f} orders."}
        for city in ("Gurugram", "Hyderabad"):
            advice[city] = f"Pausing helps only if {100 * trial[city]['saving_needed']:.0f}% or more of the night store cost stops."
        cards.show_cities([cards.city(city, word, tone, trial[city]["expected"], trial[city]["needed"], money[city], lowest, highest, advice[city])
                           for city, word, tone in VERDICTS])
        st.caption("One square is one order at one store on one night, estimated from customers who always paid. "
                   "Point at or tap a city to see its money.")

    left, right = st.columns([1.2, 1])
    with left.container(border=True, height="stretch"):
        heading = st.empty()
        c = st.container(horizontal=True, gap="medium", key="cost-choices")  # moves to two lines when there is no room
        refund_cost = c.segmented_control("Refund value Zippto loses", ["Nothing", "22%", "All of it"], default="Nothing",
                                          required=True, key="refund_cost")
        discount_cost = c.segmented_control("Share of discounts Zippto pays", ["22%", "All of it"], default="22%",
                                            required=True, key="discount_cost")
        o = d["options"][COST_VIEWS[refund_cost, discount_cost]]
        if o["C"][1] > 0:
            heading.subheader("Charging everyone and pausing two cities turns the loss into a small gain")
        elif o["Bengaluru only"][1] > 0:
            heading.subheader("On these costs, Bengaluru still gains but Mumbai drags the pair towards zero")
        elif o["Bengaluru only"][2] > 0:
            heading.subheader("On these costs, even Bengaluru alone only about breaks even")
        else:
            heading.subheader("On these costs, every version of night delivery loses money")
        st.plotly_chart(charts.options([
            ("Keep as is", *o["A"]), ("All 4 cities, all pay", *o["B"]),
            ("Bengaluru + Mumbai, all pay", *o["C"]), ("Bengaluru only, all pay", *o["Bengaluru only"]),
            ("Stop all nights", *o["D"])]), width="stretch", config={"displayModeBar": False})
        st.caption("Night margin over the same 8 weeks. Lines show the 95% range. The first choice in each row is the cost sheet's own rule.")
    with right.container(border=True, height="stretch"):
        st.subheader("What would change this answer")
        st.markdown(
            f"- **Refunds.** The cost sheet leaves them out. Bengaluru stays ahead until they cost "
            f"{100 * refund['Bengaluru only']:.0f}% of their value. With Mumbai, the limit is {100 * refund['C']:.0f}%.\n"
            f"- **Discounts.** The cost sheet counts only 22% of each one. Bengaluru stays ahead until Zippto pays "
            f"{100 * discount['Bengaluru only']:.0f}% of them. With Mumbai, the limit is {100 * discount['C']:.0f}%.\n"
            f"- **Mumbai's trial.** It has about a {100 * trial['Mumbai']['trial_chance']:.0f}% chance of passing. If it averages fewer than "
            f"{trial['Mumbai']['needed']:.1f} orders per store each night from 4 to 31 January 2027, pause it. "
            f"The same rule applies to Bengaluru at {trial['Bengaluru']['needed']:.1f}.\n"
            f"- **Store costs.** Pausing pays only if at least "
            f"{100 * max(d['break_even'][c]['saving_needed'] for c in ('Gurugram', 'Hyderabad')):.0f}% of the night store cost really goes away.\n"
            f"- **Day orders.** They didn't fall when nights began, so we assume they won't change if nights stop. No city has tested that.")

    weekly = [sum(f["weekly"][c][str(w)] for c in f["weekly"]) for w in range(1, 9)]
    predicted = [sum(f["forecast"][c][str(w)] for c in f["forecast"]) for w in range(9, 13)]
    panel(f"If nothing changes, expect about {round(predicted[0], -2):,.0f} night orders a week",
          charts.forecast(weekly, predicted, f["total_miss"]),
          "Forecast for 23 November to 20 December 2026. Eight weeks of data can't show holidays or festivals.")


# ---------- Explore ----------

FILTER_DEFAULTS = {"period": "Since launch", "city": [], "band": [], "week": [], "group": "Everyone"}


def clear_filters():
    for key, value in FILTER_DEFAULTS.items():
        st.session_state[key] = value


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
        weekly = metrics.by_week(con, filters)
        split = {name: metrics.headline(con, {**filters, "is_night": [flag]}) for name, flag in (("Night", True), ("Day", False))}

        def money(value):
            return f"\u20b9{value / 1e7:,.2f} crore" if value >= 1e7 else lakh(value)

        def lines(key, show):
            out = []
            for name, part in split.items():
                if part["orders"]:
                    tone = ' class="bad"' if key == "margin" and part[key] < 0 else ""
                    out.append(f"{name} <b{tone}>{show(part[key])}</b>")
            return out

        night = split["Night"]
        word, tone = ("Night loss", "bad") if night["orders"] and night["margin"] < 0 else ("", "")
        percent, exact = (lambda v: f"{v:.2f}%"), (lambda v: rupees(v, 2))
        cards.show([
            cards.card("Orders", f"{m['orders']:,}", lines("orders", lambda v: f"{v:,}"), trend=list(weekly.orders)),
            cards.card("Sales (GMV)", money(m["gmv"]), lines("gmv", money), trend=list(weekly.gmv)),
            cards.card("Average order value", exact(m["aov"]), lines("aov", exact), trend=list(weekly.aov)),
            cards.card("Margin per order", exact(m["margin"]), lines("margin", exact), word, tone, list(weekly.margin)),
            cards.card("Repeat rate", percent(m["repeat_rate"]), lines("repeat_rate", percent)),
            cards.card("On time", percent(m["on_time"]), lines("on_time", percent), trend=list(weekly.on_time)),
        ], "three")
        with st.expander("How these are worked out"):
            st.markdown(
                "- **Margin per order:** 22% of the sale after discount, plus the delivery fee, minus rider, packaging and night store cost. Refunds are not included.\n"
                "- **Repeat rate:** customers with 2 or more orders, out of customers with at least 1, within your filters.\n"
                "- **On time:** each order against its own promise, which is 15 minutes at night and 10 by day.\n"
                "- **Small lines:** the same number week by week.")


def store_section(con, filters):
    table = metrics.stores(con, filters)
    has_nights = table.night_margin.notna().any()
    st.subheader("Pick a store to see its nights" if has_nights else "Stores")
    columns = {
        "store_id": "Store", "city": "City", "orders": st.column_config.NumberColumn("Orders", format="localized"),
        "orders_per_night": st.column_config.NumberColumn("Per night", format="%.1f", help="Orders each night"),
        "night_margin": st.column_config.NumberColumn("Night, \u20b9", format="%.2f", help="Margin per night order"),
        "day_margin": st.column_config.NumberColumn("Day, \u20b9", format="%.2f", help="Margin per day order"),
        "on_time": st.column_config.NumberColumn("On time", format="%.1f%%")}
    left, right = st.columns([1.25, 1])
    order = ["store_id", "night_margin", "orders_per_night", "day_margin", "city", "orders", "on_time"]
    shown = [c for c in order if table[c].notna().any()]
    picked = left.dataframe(table, hide_index=True, width="stretch", height=380, column_order=shown, column_config=columns,
                            on_select="rerun", selection_mode="single-row", key="stores").selection.rows
    if not has_nights:
        return
    row = table.iloc[picked[0] if picked and picked[0] < len(table) else 0]
    with right.container(border=True):
        if row.orders_per_night != row.orders_per_night:  # empty: this store has no nights
            st.subheader(f"{row.store_id} is not open at night")
            return
        nights = metrics.nights(con, filters, row.store_id)
        lost = int((nights.margin < 0).sum())
        st.subheader(f"{row.store_id} lost money on {lost} of {len(nights)} nights")
        st.plotly_chart(charts.store_nights(nights), width="stretch", config={"displayModeBar": False})
        st.caption("A store costs \u20b92,300 a night, shared equally by that night's orders. If your filters leave "
                   "some orders out, their share of the cost is left out too.")


def explore_page():
    con = database().cursor()
    filters = choose_filters(con)
    m = metrics.headline(con, filters)
    if not m["orders"]:
        st.info("No orders match these filters. Remove one, or press Clear.")
        return
    metric_cards(con, filters, m)

    bands = metrics.by(con, filters, "hour_band")
    parts = metrics.night_parts(con, filters)
    split = {k: v for k, v in con.execute(
        f"SELECT is_night, avg(margin) FROM orders WHERE {metrics.where(filters)[0]} GROUP BY is_night",
        metrics.where(filters)[1]).fetchall()}
    title = "; ".join(f"{name} orders {'lose' if split[k] < 0 else 'earn'} {rupees(abs(split[k]), 2)} each"
                      for k, name in ((True, "night"), (False, "day")) if k in split)
    band_chart = charts.margin_by_band(bands, show_empty=not filters["hour_band"])
    if parts[0][1] is None:
        panel(title[0].upper() + title[1:], band_chart, "Margin per order by hour of the day.")
    else:
        left, right = st.columns(2)
        with left:
            panel(title[0].upper() + title[1:], band_chart, "Margin per order by hour of the day.")
        with right:
            panel(f"The store takes {rupees(-parts[3][1])} of the {rupees(parts[0][1])} a night order brings in",
                  charts.build_up(parts), "Net revenue is 22% of the sale after discount, plus the delivery fee.")

    weekly = metrics.by(con, filters, "week_start")
    share = 100 * weekly[weekly.is_night].orders.sum() / m["orders"]
    panel(f"Nights are {share:.0f}% of these orders" if 0 < share < 100
          else "Only night orders are selected" if share else "Only day orders are selected", charts.orders_by_week(weekly))
    with st.container(key="section-stores"):
        store_section(con, filters)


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
as_is = r["decision"]["options"]["Official"]
night = metrics.headline(database().cursor(), {"since_launch": [True], "is_night": [True]})
day = metrics.headline(database().cursor(), {"since_launch": [True], "is_night": [False]})
with dashboard:
    st.markdown(cards.STYLE + cards.hero(
        "Only in the right cities, and only for a fee.",
        f"In its first 8 weeks, midnight-to-4 AM delivery lost <b>{lakh(-as_is['A'][0])}</b>. "
        f"Charging everyone and keeping just Bengaluru and Mumbai would have made about <b>{lakh(as_is['C'][0])}</b> instead, on the company's own cost sheet.",
        metrics.by_hour(database().cursor()),
        f"Night orders lose {rupees(-night['margin'], 2)} each", f"Day orders earn {rupees(day['margin'], 2)} each"), unsafe_allow_html=True)
    cards.show_hour_readout()
    pages = st.tabs(["The answer", "Explore", "Experiment", "Ask the data"])
    with pages[0]:
        answer_page(r)
    with pages[1]:
        explore_page()
    with pages[2]:
        experiment_page(r)
    with pages[3], st.container(key="section-ask"):
        ask_page()
