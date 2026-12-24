"""The night-blue top of the page, the cards, and the spacing."""
from math import ceil

import streamlit as st

from charts import LOSS, NIGHT, rupees

DEEP = "#0C1730"  # midnight: the band at the top, and the opening
COVERS = "#7292B9"  # an order that helps pay for the store. NIGHT blue marks the ones to spare, LOSS red the missing ones
DAYLIGHT = "#F0E2C2"  # the day hours on that band, kept pale so the night loss stands out

STYLE = """
<style>
.block-container {max-width: 1280px; padding: 0 5rem 5rem;}
/* Room to breathe: wide gaps between sections, small ones inside a section. A container with no key is a bordered box. */
[data-testid="stTabs"] [role="tablist"] {gap: 28px;}
[data-testid="stTabPanel"] {padding-top: 32px;}
[data-testid="stTabPanel"] > [data-testid="stVerticalBlock"] {gap: 40px;}
[data-testid="stTabPanel"] [data-testid="stHorizontalBlock"] {gap: 24px;}
[data-testid="stTabPanel"] [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"]:not([class*="st-key"]) {padding: 24px 26px;}
[data-testid="stTabPanel"] li {margin-bottom: .5rem;}
.st-key-section-what-if > [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"] {padding: 0 !important;}  /* st.fragment adds this layer */
.st-key-filters [data-testid="stHorizontalBlock"], .st-key-section-ask [data-testid="stHorizontalBlock"] {gap: 16px !important;}
[data-testid="stHeader"] {background: transparent;}
[data-testid="stHeader"] button, [data-testid="stHeader"] a, [data-testid="stHeader"] span {color: #8FA6C4 !important;}
[data-testid="stToolbarActionButtonIcon"] {filter: invert(0.65);}
h3 {padding-top: 0 !important;}
/* The band fills the window's width without making the page scroll sideways. It is its own layer, and reaches
   a full screen above the page, so the opening can slide it down over everything. */
.hero {position: relative; z-index: 0; color: #FFFFFF; padding: 44px 0 22px; margin-bottom: 14px;}
.hero .band {position: absolute; z-index: -1; inset: -110vh 0 0; background: %(deep)s; box-shadow: 0 0 0 100vmax %(deep)s; clip-path: inset(0 -100vmax);}
.hero .title {font-size: 2.1rem; font-weight: 600; letter-spacing: -.025em; line-height: 1.2; margin: 0 0 10px;}
.hero p {max-width: 54rem; margin: 0 0 22px; color: #C5CDDC; line-height: 1.55;} .hero p b {color: #FFFFFF; font-weight: 600;}
.hours {position: relative; display: grid; grid-template-columns: repeat(24, 1fr); gap: 4px; height: 176px;}
.hours .hour {position: relative;} .hours .tip {display: none;}
/* Reading one hour: the other bars soften, and a small bar with the numbers glides above it (see HOURS_JS). */
.hours {touch-action: pan-y;} .hours:focus {outline: none;} .hours:focus-visible {outline: 2px solid #FFFFFF; outline-offset: 8px; border-radius: 4px;}
.hours .bar, .hours .note {transition: opacity .25s;} .hours.reading .bar {opacity: .5;} .hours.reading .on .bar {opacity: 1;}
.hours.reading .note.day {opacity: 0;}
.hours .readout {position: absolute; z-index: 2; left: 0; top: 0; padding: 7px 14px; border-radius: 6px; background: #FFFFFF; color: #59616B; font-size: .92rem;
                 line-height: 1.4; white-space: nowrap; font-variant-numeric: tabular-nums; pointer-events: none; opacity: 0;
                 transition: transform .38s cubic-bezier(.25, .8, .2, 1), opacity .2s;}
.hours.reading .readout {opacity: 1;} .hours .readout b {font-weight: 600; color: #16191D;} .hours .readout b.bad {color: %(loss)s;}
.hours .readout > b, .hours .readout > span {margin-right: 16px;} .hours .readout > :last-child {margin-right: 0;}
.hours .bar {position: absolute; left: 0; right: 0; background: %(daylight)s;}
.hours .up {bottom: 40px; border-radius: 3px 3px 0 0; transform-origin: bottom;}
.hours .down {top: 136px; border-radius: 0 0 3px 3px; background: #FF7B68; transform-origin: top;}
.hours .zero {position: absolute; left: 0; right: 0; top: 135px; height: 1px; background: #46557A;}
.hours .note {position: absolute; left: 0; bottom: 50px; width: 23%%; font-size: .92rem; line-height: 1.35; color: #FFA698; font-weight: 600;}
.hours .note.day {left: 25%%; bottom: auto; top: 6px; width: auto; color: %(daylight)s;}
.ticks {display: grid; grid-template-columns: repeat(24, 1fr); gap: 4px; font-size: .78rem; color: #AEBBD0; margin-top: 2px;}
.ticks span {white-space: nowrap;}
.key {display: flex; flex-wrap: wrap; gap: 6px 26px; font-size: .84rem; color: #59616B; margin: 0 0 20px;}
.key i {display: inline-block; width: 11px; height: 11px; border-radius: 2px; margin-right: 7px; box-sizing: border-box;}
.key .covers {background: %(covers)s;} .key .spare {background: %(night)s;} .key .missing {border: 1.5px solid %(loss)s; background: #FBEFED;}
/* The city cards. The one you point at, tap or tab to grows, and its neighbours give up the space. Its edge slides open
   to uncover the money, which is already lying there. The row keeps its height, so nothing below it jumps. */
.cities {display: flex; gap: 20px; margin-bottom: 1.25rem; --move: .75s cubic-bezier(.35, .12, .1, 1); --chart: 198px;}
.cities .pair {display: contents;}
.city {position: relative; flex: 1 1 0; min-width: 0; height: 256px; overflow: hidden; box-sizing: border-box; padding: 20px 22px;
       border: 1px solid #E3E6EA; border-radius: 8px; background: #FFFFFF; container-type: inline-size; cursor: default;
       transition: flex-grow var(--move) 60ms, box-shadow var(--move) 60ms, border-color var(--move) 60ms;}
.city:hover, .city:focus {flex-grow: 3.3; border-color: #C3CCD8; box-shadow: 0 6px 20px rgba(12, 23, 48, .09); outline: none;}
.city:focus-visible {border-color: %(night)s; box-shadow: 0 0 0 2px %(night)s;}
.city .top {display: flex; justify-content: space-between; gap: 6px; height: 22px; white-space: nowrap; font-size: clamp(.75rem, 6.6cqi, .875rem); color: #59616B;}
.city .word {font-weight: 600;} .city .bad {color: %(loss)s;} .city .good {color: %(night)s;}
.city .glance {width: min(100%%, var(--chart)); white-space: nowrap;}
.city .value {height: 54px; line-height: 48px; font-size: clamp(1.25rem, 12.4cqi, 1.9rem); font-weight: 600; color: #16191D;}
.city .unit {font-size: clamp(.72rem, 6.2cqi, .84rem); font-weight: 400; color: #59616B;}
.city svg {display: block; width: 100%%; height: auto;}
.city .gap {margin-top: 14px; font-size: clamp(.78rem, 6.8cqi, .92rem); font-weight: 600; color: #16191D;}
.city .needs {margin-left: 6px; font-weight: 400; color: #59616B;}
.city .more {position: absolute; top: 52px; left: calc(var(--chart) + 56px); width: 224px; font-size: .84rem; line-height: 1.7; color: #59616B;}
.city .more, .city .needs {opacity: 0; transition: opacity .15s;}
.city:hover .more, .city:focus .more, .city:hover .needs, .city:focus .needs {opacity: 1; transition: opacity .4s .22s;}
.city .more b {font-weight: 600; color: #16191D;} .city .more b.bad {color: %(loss)s;}
.city .row {display: flex; justify-content: space-between;} .city .chance {font-size: .78rem; white-space: nowrap;}
.city .more .next {margin: 14px 0 0; font-size: .84rem; line-height: 1.5; color: #16191D;}
.city .now, .city .pays {display: inline-block; width: 10px; height: 10px; border-radius: 50%%; box-sizing: border-box; margin-right: 7px;}
.city .now {border: 2px solid #59616B; background: #FFFFFF;} .city .pays {background: %(night)s;} .city .pays.bad {background: %(loss)s;}
.city .track {position: relative; height: 12px; margin: 10px 5px 8px;} .city .track * {position: absolute; margin: 0;}
.city .track .base {left: 0; right: 0; top: 5.5px; height: 1px; background: #D5DAE0;} .city .track .zero {top: -1px; width: 1.5px; height: 14px; background: #16191D;}
.city .track .range {top: 4.5px; height: 3px; border-radius: 2px; background: #9DB5CE;} .city .track .range.bad {background: #E5A79F;}
.city .track .now, .city .track .pays {top: 1px; transform: translateX(-50%%);}
@media (max-width: 1080px) {  /* two rows of two */
  .block-container {padding-left: 2.5rem; padding-right: 2.5rem;}
  .cities {flex-direction: column; --chart: 220px;} .cities .pair {display: flex; gap: 20px;}
  .city {height: 266px;} .city:hover, .city:focus {flex-grow: 2.9;}
}
@media (min-width: 960px) and (max-width: 1080px) {.city .more {width: 296px;}}
@media (max-width: 900px) {.cities {--chart: 204px;}}
@media (max-width: 640px) {  /* one under another: the open card grows downwards */
  [data-testid="stTabPanel"] > [data-testid="stVerticalBlock"] {gap: 32px;}
  [data-testid="stTabPanel"] [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"]:not([class*="st-key"]) {padding: 18px 16px;}
  .cities {--chart: 150px;} .cities, .cities .pair {gap: 14px; flex-direction: column;}
  .city {flex: none; height: 142px; padding: 18px; transition: height var(--move), box-shadow var(--move), border-color var(--move);}
  .city:hover, .city:focus {height: 348px;}
  .city .glance {width: 100%%; display: grid; grid-template: "value chart" 58px "gap chart" 40px / 1fr var(--chart); padding-top: 6px;}
  .city .value {height: auto; line-height: 30px; font-size: 1.6rem;} .city .unit {display: block; line-height: 16px;}
  .city svg {grid-area: chart;} .city .gap {margin: 0; line-height: 19px;} .city .needs {display: block; margin: 0;}
  .city .more {top: 152px; left: 18px; right: 18px; width: auto;}
}
/* The plans. The bar slides to the new result, and a grey block stays behind to show where it was on the cost sheet. */
.plans {margin-bottom: 1rem; --slide: .9s cubic-bezier(.45, .05, .15, 1);}
.plan {display: grid; grid-template-columns: 196px minmax(0, 1fr) 118px; column-gap: 18px; align-items: center; height: 64px; outline: none;}
.plan.head {height: 26px;} .plan:focus-visible {box-shadow: 0 0 0 2px %(night)s; border-radius: 6px;}
.plan .name, .plan .result {position: relative; font-size: .92rem; line-height: 20px; color: #59616B; white-space: nowrap;}
.plan .result {text-align: right; font-variant-numeric: tabular-nums;} .plan.ours .name, .plan.ours .result {font-weight: 600; color: #16191D;}
.plan .under {position: absolute; top: 100%%; left: 0; font-size: .78rem; font-weight: 400; line-height: 17px; color: #59616B; transition: opacity .3s;}
.plan .result .under {left: auto; right: 0; font-weight: 500; color: %(loss)s; opacity: 0; transition: opacity .5s;} .plan.moved .result .under {opacity: 1;}
.plan .spread {opacity: 0;} .plan:hover .spread, .plan:focus .spread, .plan:hover .bars .reach, .plan:focus .bars .reach {opacity: 1;}
.plan:hover .tag, .plan:focus .tag {opacity: 0;}
.plan .bars {position: relative; height: 100%%;} .plan .bars i {position: absolute; top: 50%%; transform: translateY(-50%%);}
.plan .bars .zero {top: 0; height: 100%%; width: 1.5px; background: #16191D; transform: translateX(-50%%);}
.plan .bars .was {height: 32px; border-radius: 4px; background: #DCE2E9; opacity: 0; transition: opacity .5s;} .plan.moved .bars .was {opacity: 1;}
.plan .bars .bar {height: 16px; border-radius: 3px; background: #9DB5CE; transition: left var(--slide), right var(--slide), background var(--slide);}
.plan .bars .bar.loss {background: #E5A79F;} .plan.ours .bars .bar {background: %(night)s;} .plan.ours .bars .bar.loss {background: %(loss)s;}
.plan .bars .reach {height: 2px; background: #16191D; opacity: 0; transition: opacity .3s, left var(--slide), right var(--slide);}
.plan .stop {position: absolute; bottom: 6px; transform: translateX(-50%%); font-size: .78rem; color: #59616B; white-space: nowrap;}
.plans .key {margin: 10px 0 0; opacity: 0; transition: opacity .5s;} .plans .key .bar {transition: background .5s;} .plans.moved .key {opacity: 1;} .plans .key .was {background: #DCE2E9;} .plans .key .bar {background: %(night)s;} .plans .key .bar.loss {background: %(loss)s;}
/* Texts that take turns: all of them lie in the same spot, so the box never changes size, and one fades into the next. */
.turns {display: grid;} .turns > * {grid-area: 1 / 1; opacity: 0; visibility: hidden; transition: opacity .22s ease-in, visibility 0s .22s;}
.turns > .on {opacity: 1; visibility: visible; transition: opacity .45s ease-out .2s, visibility 0s .2s;}
.finding {padding-bottom: 1rem; font-size: 1.05rem; font-weight: 600; line-height: 1.2; color: #16191D;}  /* looks like st.subheader */
.st-key-what-if button {transition: background-color .3s, color .3s, border-color .3s !important;}
.means {margin: 2px 0 1.4rem; font-size: .84rem; line-height: 1.5; color: #59616B;} .means b {display: block; font-weight: 600; color: %(loss)s;}
.limits {display: grid; grid-template-columns: repeat(4, 1fr); gap: 28px 32px; margin: 4px 0 1.5rem;}
.limit {border-top: 1px solid #D5DAE0; padding-top: 14px; font-size: .84rem; line-height: 1.55; color: #59616B;}
.limit .number {font-size: 1.5rem; font-weight: 600; line-height: 1.3; color: #16191D; margin: 2px 0 8px;} .limit .unit {font-size: .84rem; font-weight: 400; color: #59616B;}
@media (max-width: 900px) {
  .limits {grid-template-columns: repeat(2, 1fr);}
  .st-key-what-if [data-testid="stHorizontalBlock"] {flex-wrap: wrap;} .st-key-what-if [data-testid="stColumn"] {min-width: 100%% !important;} 
}
@media (max-width: 640px) {
  .limits {grid-template-columns: 1fr; gap: 20px;}
  .means {margin-bottom: 1rem;}
  .plans {display: flex; flex-direction: column;} .plan {order: 2;} .plan.head {order: 0;} .plan.ours {order: 1;} .plans .key {order: 3;}  /* our plan first, next to the buttons */
  .plan {grid-template: "name result" 40px "bars bars" 34px / minmax(0, 1fr) auto; height: auto; gap: 2px 8px; margin-bottom: 14px; align-items: start;}
  .plan .bars {grid-area: bars;} .plan .result {grid-area: result;} .plan .name, .plan .result {font-size: .86rem;}
  .plan.head {grid-template: "bars bars" 22px / minmax(0, 1fr) auto; margin: 0;} .plan.head > span:empty {display: none;} .plan .stop {transform: translateX(calc(-100%% + 24px));}
}
@media (prefers-reduced-motion: reduce) {.plan *, .turns > *, .plans .key {transition: none !important;} .city, .city *, .hours * {transition: none !important;}}
.st-key-hour-readout, .st-key-count-numbers {position: absolute;}  /* takes no room */
.cards {display: grid; gap: 20px; margin-bottom: 1rem;}  /* Streamlit pulls whatever follows up by 1rem */
.cards.three {grid-template-columns: repeat(3, 1fr);} .cards.four {grid-template-columns: repeat(4, 1fr);}
.card {border: 1px solid #E3E6EA; border-radius: 8px; padding: 20px 22px; min-width: 0;}
.card .top {display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0 8px; font-size: .875rem; color: #59616B;}
.card .word {font-weight: 600; white-space: nowrap;}
.card .main {display: flex; justify-content: space-between; align-items: center; gap: 8px; margin: 8px 0 10px;}
.card .value {font-size: 1.6rem; font-weight: 600; line-height: 1.25; color: #16191D; white-space: nowrap;}
.card .unit {font-size: .84rem; font-weight: 400; color: #59616B;}
.card .line {font-size: .84rem; line-height: 1.65; color: #59616B;}
.card b {font-weight: 600; color: #16191D;} .card .bad, .card b.bad {color: %(loss)s;} .card .good {color: %(night)s;}
.cards.four .word {width: 100%%;}  /* on its own line in every card, so the numbers line up */
@media (max-width: 900px) {  /* tablets: boxes sit under each other instead of being squeezed side by side */
  .cards.four {grid-template-columns: repeat(2, 1fr);} .card svg {display: none;}
  [data-testid="stTabPanel"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"],
  .st-key-section-stores [data-testid="stHorizontalBlock"], .st-key-filters [data-testid="stHorizontalBlock"] {flex-wrap: wrap;}
  [data-testid="stTabPanel"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"],
  .st-key-section-stores [data-testid="stColumn"] {min-width: 100%% !important;}
  .st-key-filters [data-testid="stColumn"] {min-width: calc(33.3%% - 11px) !important; flex: 1 1 calc(33.3%% - 11px) !important;}
}
@media (max-width: 640px) {
  .block-container {padding-left: 1rem; padding-right: 1rem;}
  .cards.three {grid-template-columns: repeat(2, 1fr);} .cards {gap: 12px;} .card {padding: 14px 14px;}
  .card .value {font-size: 1.25rem;} .card .line {font-size: .78rem;}
  .card .top {font-size: .8rem;}
  .hero {padding-top: 44px;} .hero .title {font-size: 1.65rem;} .hours, .ticks {gap: 2px;}
  .hours .readout {font-size: .84rem; padding: 6px 11px;} .hours .readout > b, .hours .readout > span {margin-right: 11px;}
  .hours .note {font-size: .78rem; width: 25%%;} .ticks .minor {visibility: hidden;}
  [data-testid="stTabs"] [role="tablist"] {gap: 12px;}  /* so all four tabs fit at 360 px */
  .st-key-filters [data-testid="stColumn"] {min-width: calc(50%% - 8px) !important; flex: 1 1 calc(50%% - 8px) !important;}
}
</style>
""" % {"loss": LOSS, "night": NIGHT, "deep": DEEP, "daylight": DAYLIGHT, "covers": COVERS}


def spark(values):
    """A small line of the weekly values. Nothing is drawn for fewer than 3 weeks."""
    if not values or len(values) < 3:
        return ""
    low, high = min(values), max(values)
    points = [(4 + 76 * i / (len(values) - 1), 24 - 18 * ((v - low) / (high - low) if high > low else 0.5))
              for i, v in enumerate(values)]
    path = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    x, y = points[-1]
    return (f'<svg width="84" height="30" aria-hidden="true"><polyline points="{path}" fill="none" stroke="{NIGHT}" '
            f'stroke-width="2" stroke-linejoin="round"/><circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="{NIGHT}"/></svg>')


def clock(hour):
    return f"{hour % 12 or 12} {'AM' if hour < 12 else 'PM'}"


def hero(title, text, hours, night_note, day_note):
    """The top of the page: the answer, and one bar for each hour of the day. The question is in opening.py.

    hours: {hour: (margin per order, orders)}. Hours with no orders are left empty.
    """
    tallest = max(margin for margin, _ in hours.values())
    bars = []
    for hour in range(24):
        if hour not in hours:
            bars.append(f'<div class="hour"><div class="tip"><b>{clock(hour)}</b><span>no orders</span></div></div>')
            continue
        margin, orders = hours[hour]
        size = max(3, abs(margin) / tallest * 92)
        bars.append(f'<div class="hour"><div class="tip"><b>{clock(hour)}</b><span><b{" class=bad" if margin < 0 else ""}>{rupees(margin, 2)}</b> per order</span>'
                    f'<span><b>{orders:,}</b> orders</span></div>'
                    f'<div class="bar {"up" if margin >= 0 else "down"}" style="height:{size:.0f}px"></div></div>')
    ticks = "".join(f'<span style="grid-column:{h + 1}"{" class=minor" if h in (4, 9, 15, 21) else ""}>{clock(h)}</span>'
                    for h in (0, 4, 6, 9, 12, 15, 18, 21))
    description = f"Margin per order for each hour of the day. {night_note}. {day_note}."
    return (f'<div class="hero"><div class="band"></div><h1 class="title">{title}</h1><p>{text}</p>'
            f'<div class="strip"><div class="hours" role="img" aria-label="{description}">{"".join(bars)}<div class="zero"></div>'
            f'<div class="note">{night_note}</div><div class="note day">{day_note}</div><div class="readout"></div></div><div class="ticks">{ticks}</div></div></div>')


def plans(rows, lowest, highest):
    """One bar for each plan, on one scale that never changes, so a longer bar always means more money.

    rows: (name, now, before, ours). now is (middle, low, high) in rupees; before is the result on the cost sheet.
    """
    lakh = lambda value: f"{rupees(value / 1e5, 2)} lakh"
    at = lambda value: 100 * (value - lowest) / (highest - lowest)
    between = lambda a, b: f"left:{at(min(a, b)):.2f}%;right:{100 - at(max(a, b)):.2f}%"
    body, any_moved = [], False
    ours_now = " loss" if next(now[0] for _, now, _, ours in rows if ours) < 0 else ""
    for name, (middle, low, high), before, ours in rows:
        moved = abs(middle - before) >= 500  # less than 0.01 lakh would show as no change
        any_moved = any_moved or moved
        spread = f"95% range {rupees(low / 1e5, 2)} to {lakh(high)}" if low != high else "What really happened"
        body.append(
            f'<div class="plan{" ours" if ours else ""}{" moved" if moved else ""}" tabindex="0">'
            f'<div class="name">{name}<span class="under tag">{"Our plan" if ours else ""}</span><span class="under spread">{spread}</span></div>'
            f'<div class="bars"><i class="was" style="{between(0, before)}"></i><i class="bar{" loss" if middle < 0 else ""}" style="{between(0, middle)}"></i>'
            f'<i class="reach" style="{between(low, high)}"></i><i class="zero" style="left:{at(0):.2f}%"></i></div>'
            f'<div class="result"><span class="count">{rupees(middle / 1e5, 2)}</span> lakh<span class="under"><span class="count">{rupees(abs(middle - before) / 1e5, 2)}</span> lakh {"better" if middle > before else "worse"}</span></div></div>')
    return (f'<div class="plans{" moved" if any_moved else ""}"><div class="plan head"><span></span><div class="bars">'
            f'<span class="stop" style="left:{at(0):.2f}%">Stop all nights: \u20b90</span></div><span></span></div>{"".join(body)}'
            f'<div class="key"><span><i class="was"></i>On the cost sheet</span><span><i class="bar{ours_now}"></i>With your choice</span></div></div>')


def turns(texts, chosen, kind):
    """All the texts a spot can show, stacked, with the chosen one visible. Screen readers get only that one.

    kind is "finding" for a title or "means" for an explanation. Streamlit rebuilds real h3 tags, so a title is a div with a heading role.
    """
    role = ' role="heading" aria-level="3"' if kind == "finding" else ""
    return f'<div class="turns {kind}"{role}>' + "".join(
        f'<div class="on">{text}</div>' if i == chosen else f'<div aria-hidden="true">{text}</div>' for i, text in enumerate(texts)) + "</div>"


COUNT_JS = """
// When a number in the plans changes, count from the old one to the new one in step with its bar.
const LENGTH = 900, EASING = "cubic-bezier(.45, .05, .15, 1)";   // the same as --slide in the page's style
const read = text => parseFloat(text.replace("\u2212", "-").replace(/[^0-9.-]/g, ""));
const write = value => (value < -0.004 ? "\u2212" : "") + "\u20b9" + Math.abs(value).toFixed(2);

export default function () {
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const seen = new WeakMap();                                  // each number: what is on screen, and its clock
  const check = () => document.querySelectorAll(".plan .count").forEach(number => {
    const known = seen.get(number), text = number.textContent;
    if (!known) { seen.set(number, { text, value: read(text) }); return; }
    if (text === known.text) return;                           // our own writing, or nothing new
    const from = known.value, to = read(text);
    known.clock?.cancel();
    if (calm) { Object.assign(known, { text, value: to }); return; }
    const clock = known.clock = new Animation(new KeyframeEffect(null, null, { duration: LENGTH, easing: EASING, fill: "both" }));
    const step = () => {
      if (known.clock !== clock) return;                       // a newer click took over
      const part = clock.effect.getComputedTiming().progress ?? 1;
      known.value = from + (to - from) * part;
      known.text = write(known.value);
      number.firstChild.nodeValue = known.text;
      if (part < 1) requestAnimationFrame(step);
    };
    clock.play();
    step();                                                    // before the browser draws, so the new number never flashes
  });
  const watcher = new MutationObserver(check);
  const waiting = setInterval(() => {
    const plans = document.querySelector(".plans");
    if (!plans) return;
    clearInterval(waiting);
    check();
    watcher.observe(plans.closest('[data-testid="stTabPanel"]'), { childList: true, characterData: true, subtree: true });
  }, 100);
  return () => { clearInterval(waiting); watcher.disconnect(); };
}
"""
_count = st.components.v2.component("zippto_count", js=COUNT_JS, isolate_styles=False)


def count_numbers():
    """Call this once, outside the box whose numbers change."""
    _count(key="count-numbers")


def limits(items):
    """The numbers that would change the decision: (what, number, unit, why)."""
    return '<div class="limits">' + "".join(
        f'<div class="limit">{what}<div class="number">{number} <span class="unit">{unit}</span></div>{why}</div>' for what, number, unit, why in items) + "</div>"


HOURS_JS = """
// Point at, tap or drag along the 24 hours, or use the arrow keys, to read one hour at a time.
export default function () {
  let reading = null;
  const strip = () => document.querySelector(".hours");

  const hide = () => { reading = null; strip()?.classList.remove("reading"); };

  const show = hour => {
    const box = strip(), hours = [...box.querySelectorAll(".hour")], readout = box.querySelector(".readout");
    if (hour === reading) return;
    const first = reading === null, column = hours[hour], tip = column.querySelector(".tip");
    reading = hour;
    hours.forEach(h => h.classList.toggle("on", h === column));
    readout.innerHTML = tip.innerHTML;

    // Always just above the tallest bar, so it only slides sideways, and never past the chart's edges.
    const tallest = Math.min(...[...box.querySelectorAll(".up")].map(bar => bar.offsetTop));
    const centre = column.offsetLeft + column.offsetWidth / 2 - readout.offsetWidth / 2;
    const x = Math.max(0, Math.min(centre, box.clientWidth - readout.offsetWidth)), y = tallest - readout.offsetHeight - 8;
    if (first) readout.style.transition = "none";          // appear in place, then glide from there
    readout.style.transform = `translate(${x}px, ${y}px)`;
    if (first) { readout.offsetWidth; readout.style.transition = ""; }
    box.classList.add("reading");
    box.setAttribute("aria-valuenow", hour);
    box.setAttribute("aria-valuetext", [...tip.children].map(part => part.textContent).join(", "));
  };

  const point = event => {
    const box = event.target.closest?.(".hours");
    if (!box) { if (event.pointerType === "mouse" || event.type === "pointerdown") hide(); return; }
    const edge = box.getBoundingClientRect();
    show(Math.max(0, Math.min(23, Math.floor(24 * (event.clientX - edge.left) / edge.width))));
  };
  const keys = event => {
    const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
    if (!event.target.matches?.(".hours")) return;
    if (event.key === "Escape") hide();
    if (step) { event.preventDefault(); show(((reading ?? (step > 0 ? -1 : 24)) + step + 24) % 24); }
  };
  const focus = event => { if (event.target.matches?.(".hours:focus-visible") && reading === null) show(0); };
  const blur = event => { if (event.target.matches?.(".hours")) hide(); };
  const leave = event => { if (event.pointerType === "mouse") hide(); };

  const waiting = setInterval(() => {                        // the chart can arrive a moment after this code
    if (!strip()) return;
    clearInterval(waiting);
    Object.entries({ tabindex: 0, role: "slider", "aria-valuemin": 0, "aria-valuemax": 23, "aria-valuenow": 0 })
      .forEach(([name, value]) => strip().setAttribute(name, value));
  }, 100);
  const events = { pointermove: point, pointerdown: point, keydown: keys, focusin: focus, focusout: blur };
  Object.entries(events).forEach(([name, run]) => document.addEventListener(name, run));
  document.documentElement.addEventListener("pointerleave", leave);
  return () => {
    clearInterval(waiting);
    Object.entries(events).forEach(([name, run]) => document.removeEventListener(name, run));
    document.documentElement.removeEventListener("pointerleave", leave);
  };
}
"""
_hour_readout = st.components.v2.component("zippto_hours", js=HOURS_JS, isolate_styles=False)


def show_hour_readout():
    """Call this after the hero is on the page."""
    _hour_readout(key="hour-readout")


def squares(gets, needs):
    """One square for each order. Part squares are drawn as parts, so 42.6 orders is 42 squares and a bit."""
    shapes = []
    for i in range(ceil(max(gets, needs))):
        x, y = 18 * (i % 10), 18 * (i // 10)
        got, needed = min(max(gets - i, 0), 1), min(max(needs - i, 0), 1)
        covers = min(got, needed)
        if needed - got > 0.15:
            shapes.append(f'<rect x="{x + 0.75}" y="{y + 0.75}" width="{12 * needed - 1.5:.1f}" height="10.5" rx="2" '
                          f'fill="#FBEFED" stroke="{LOSS}" stroke-width="1.5"/>')
        if covers:
            shapes.append(f'<rect x="{x}" y="{y}" width="{12 * covers:.1f}" height="12" rx="2" fill="{COVERS}"/>')
        if got > needed:
            shapes.append(f'<rect x="{x + 12 * needed:.1f}" y="{y}" width="{12 * (got - needed):.1f}" height="12" rx="2" fill="{NIGHT}"/>')
    return (f'<svg viewBox="0 0 174 84" role="img" aria-label="A store would get {gets:.1f} orders a night and needs {needs:.1f}">'
            f'{"".join(shapes)}</svg>')


def city(name, word, tone, gets, needs, money, lowest, highest, advice):
    """One city: the verdict and the squares at first glance, the money when it is open.

    money: as_is, pays, low and high, in rupees over the 8 weeks. lowest and highest set one scale for every city.
    """
    gap = abs(gets - needs)
    gap = f"{gap:.0f}" if gap >= 1 else f"{gap:.1f}"
    at = lambda value: f"{100 * (value - lowest) / (highest - lowest):.1f}%"
    bad = lambda value: "bad" if value < 0 else ""
    return (
        f'<div class="city" tabindex="0"><div class="top"><span>{name}</span><span class="word {tone}">{word}</span></div><div class="glance">'
        f'<div class="value">{gets:.1f} <span class="unit">orders a night</span></div>{squares(gets, needs)}'
        f'<div class="gap">{gap} {"to spare" if gets >= needs else "short"} <span class="needs">needs {needs:.1f}</span></div></div>'
        f'<div class="more"><div>Night margin over 8 weeks</div>'
        f'<div class="row"><span><i class="now"></i>Now</span><b class="{bad(money["as_is"])}">{rupees(money["as_is"])}</b></div>'
        f'<div class="row"><span><i class="pays {bad(money["pays"])}"></i>If everyone pays</span><b class="{bad(money["pays"])}">{rupees(money["pays"])}</b></div>'
        f'<div class="track"><i class="base"></i><i class="zero" style="left:{at(0)}"></i>'
        f'<i class="range {bad(money["pays"])}" style="left:{at(money["low"])};right:calc(100% - {at(money["high"])})"></i>'
        f'<i class="now" style="left:{at(money["as_is"])}"></i><i class="pays {bad(money["pays"])}" style="left:{at(money["pays"])}"></i></div>'
        f'<div class="chance">95% range {rupees(money["low"])} to {rupees(money["high"])}</div><p class="next">{advice}</p></div></div>')


def show_cities(cities):
    """Four cards in a row, or two rows of two on a tablet."""
    pairs = "".join(f'<div class="pair">{"".join(cities[i:i + 2])}</div>' for i in range(0, len(cities), 2))
    st.markdown('<div class="key"><span><i class="covers"></i>Covers the store\'s cost</span>'
                '<span><i class="spare"></i>To spare</span><span><i class="missing"></i>Still missing</span></div>'
                f'<div class="cities">{pairs}</div>', unsafe_allow_html=True)


def card(label, value, lines, word="", tone="", trend=None):
    """tone colours the verdict word: 'good', 'bad' or nothing."""
    body = "".join(f'<div class="line">{line}</div>' for line in lines)
    return (f'<div class="card"><div class="top"><span>{label}</span><span class="word {tone}">{word}</span></div>'
            f'<div class="main"><span class="value">{value}</span>{spark(trend)}</div>{body}</div>')


def show(cards, columns):
    st.markdown(f'<div class="cards {columns}">{"".join(cards)}</div>', unsafe_allow_html=True)
