"""The night-blue top of the page, the cards, and the spacing."""
import streamlit as st

from charts import LOSS, NIGHT, rupees

DEEP = "#0C1730"  # midnight: the band at the top, and the opening
DAYLIGHT = "#F0E2C2"  # the day hours on that band, kept pale so the night loss stands out

STYLE = """
<style>
.block-container {max-width: 1160px; padding-top: 0; padding-bottom: 4rem;}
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
.hours .hour {position: relative;} .hours .hour:hover .bar {filter: brightness(1.2);}
.hours .bar {position: absolute; left: 0; right: 0; background: %(daylight)s;}
.hours .up {bottom: 40px; border-radius: 3px 3px 0 0; transform-origin: bottom;}
.hours .down {top: 136px; border-radius: 0 0 3px 3px; background: #FF7B68; transform-origin: top;}
.hours .zero {position: absolute; left: 0; right: 0; top: 135px; height: 1px; background: #46557A;}
.hours .note {position: absolute; left: 0; bottom: 50px; width: 23%%; font-size: .92rem; line-height: 1.35; color: #FFA698; font-weight: 600;}
.hours .note.day {left: 25%%; bottom: auto; top: 6px; width: auto; color: %(daylight)s;}
.ticks {display: grid; grid-template-columns: repeat(24, 1fr); gap: 4px; font-size: .78rem; color: #AEBBD0; margin-top: 2px;}
.ticks span {white-space: nowrap;}
.meter {position: relative; height: 8px; border-radius: 4px; background: #EDF0F3; margin: 8px 0 10px;}
.meter .fill {position: absolute; inset: 0 auto 0 0; border-radius: 4px;}
.meter .need {position: absolute; top: -4px; width: 2px; height: 16px; background: #16191D;}
.cards {display: grid; gap: 12px; margin: 4px 0 20px;}
.cards.three {grid-template-columns: repeat(3, 1fr);} .cards.four {grid-template-columns: repeat(4, 1fr);}
.card {border: 1px solid #E3E6EA; border-radius: 8px; padding: 14px 16px; min-width: 0;}
.card .top {display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0 8px; font-size: .875rem; color: #59616B;}
.card .word {font-weight: 600; white-space: nowrap;}
.card .main {display: flex; justify-content: space-between; align-items: center; gap: 8px; margin: 4px 0 6px;}
.card .value {font-size: 1.6rem; font-weight: 600; line-height: 1.25; color: #16191D; white-space: nowrap;}
.card .unit {font-size: .84rem; font-weight: 400; color: #59616B;}
.card .line {font-size: .84rem; line-height: 1.5; color: #59616B;}
.card b {font-weight: 600; color: #16191D;} .card .bad, .card b.bad {color: %(loss)s;} .card .good {color: %(night)s;}
@media (max-width: 900px) {.cards.four {grid-template-columns: repeat(2, 1fr);}}
@media (max-width: 640px) {
  .block-container {padding-left: 1rem; padding-right: 1rem;}
  .cards.three {grid-template-columns: repeat(2, 1fr);} .cards {gap: 8px;} .card {padding: 11px 12px;}
  .card .value {font-size: 1.25rem;} .card svg {display: none;} .card .line {font-size: .78rem;}
  .card .top {font-size: .8rem;}
  .hero {padding-top: 44px;} .hero .title {font-size: 1.65rem;} .hours, .ticks {gap: 2px;}
  .hours .note {font-size: .78rem; width: 25%%;} .ticks .minor {visibility: hidden;}
  .st-key-filters [data-testid="stHorizontalBlock"] {flex-wrap: wrap;}
  .st-key-filters [data-testid="stColumn"] {min-width: calc(50%% - 8px) !important; flex: 1 1 calc(50%% - 8px) !important;}
}
</style>
""" % {"loss": LOSS, "night": NIGHT, "deep": DEEP, "daylight": DAYLIGHT}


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
            bars.append(f'<div class="hour" title="{clock(hour)}: no orders"></div>')
            continue
        margin, orders = hours[hour]
        size = max(3, abs(margin) / tallest * 92)
        bars.append(f'<div class="hour" title="{clock(hour)}: {rupees(margin, 2)} per order, {orders:,} orders">'
                    f'<div class="bar {"up" if margin >= 0 else "down"}" style="height:{size:.0f}px"></div></div>')
    ticks = "".join(f'<span style="grid-column:{h + 1}"{" class=minor" if h in (4, 9, 15, 21) else ""}>{clock(h)}</span>'
                    for h in (0, 4, 6, 9, 12, 15, 18, 21))
    description = f"Margin per order for each hour of the day. {night_note}. {day_note}."
    return (f'<div class="hero"><div class="band"></div><h1 class="title">{title}</h1><p>{text}</p>'
            f'<div class="strip"><div class="hours" role="img" aria-label="{description}">{"".join(bars)}<div class="zero"></div>'
            f'<div class="note">{night_note}</div><div class="note day">{day_note}</div></div><div class="ticks">{ticks}</div></div></div>')


def meter(value, needed, colour, full=50):
    """A bar for the orders a store gets, with a tick at the number it needs."""
    return (f'<div class="meter" role="img" aria-label="{value:.1f} orders against {needed:.1f} needed">'
            f'<div class="fill" style="width:{100 * value / full:.0f}%;background:{colour}"></div>'
            f'<div class="need" style="left:{100 * needed / full:.0f}%"></div></div>')


def card(label, value, lines, word="", tone="", trend=None):
    """tone colours the verdict word: 'good', 'bad' or nothing."""
    body = "".join(line if line.startswith("<div") else f'<div class="line">{line}</div>' for line in lines)
    return (f'<div class="card"><div class="top"><span>{label}</span><span class="word {tone}">{word}</span></div>'
            f'<div class="main"><span class="value">{value}</span>{spark(trend)}</div>{body}</div>')


def show(cards, columns):
    st.markdown(f'<div class="cards {columns}">{"".join(cards)}</div>', unsafe_allow_html=True)
