"""The first page: tiles of different sizes, the most important ones biggest. The colours and the look of a tile are in cards.py."""
from math import ceil

import streamlit as st

from cards import COVERS
from charts import LOSS, NIGHT, rupees

STYLE = """
<style>
/* ---------- The grid: 12 columns, and each tile takes some of them ---------- */
.st-key-bento {display: grid !important; grid-template-columns: repeat(12, minmax(0, 1fr)); gap: 18px !important; align-items: stretch !important;}
.st-key-bento > * {grid-column: span 12; width: auto !important; height: auto !important; min-width: 0; display: grid; grid-template-columns: minmax(0, 1fr);}
.st-key-bento > :has(> .st-key-tile-main) {grid-column: span 8; grid-row: span 2; position: relative; z-index: 1;}
.st-key-bento > :has(> .st-key-tile-gain), .st-key-bento > :has(> .st-key-tile-lift), .st-key-bento > :has(> .st-key-tile-small) {grid-column: span 4;}
.st-key-bento > :has(> .st-key-tile-what) {grid-column: span 7;} .st-key-bento > :has(> .st-key-tile-cities), .st-key-bento > :has(> .st-key-tile-next-weeks) {grid-column: span 5;}
.st-key-bento > :has(> .st-key-tile-ask) {grid-column: span 3;}
[class*="st-key-tile-"] {width: 100% !important; height: 100% !important; box-sizing: border-box; padding: 24px 26px; border-radius: 22px; background: #FFFFFF; box-shadow: var(--shadow); min-width: 0;}
.st-key-tile-main, .st-key-tile-cities, .st-key-tile-small {padding: 0; background: none; box-shadow: none;}
/* Tiles made of plain HTML fill their whole space. */
[class*="st-key-tile-"]:not(.st-key-tile-what), [class*="st-key-tile-"]:not(.st-key-tile-what) :is([data-testid="stElementContainer"], [data-testid="stMarkdown"], [data-testid="stMarkdown"] > div, [data-testid="stMarkdownContainer"]) {display: grid !important; grid-template: 1fr / minmax(0, 1fr); align-content: stretch !important; align-items: stretch !important; width: 100% !important; min-width: 0;}
.st-key-bento [data-testid="stMarkdownContainer"] {margin-bottom: 0 !important;}
.tile-title {font-size: 1.05rem; font-weight: 600; line-height: 1.3; color: var(--ink); text-wrap: balance;} .tile-note {font-size: .84rem; line-height: 1.5; color: var(--quiet);}

/* ---------- The answer and the 24 hours ---------- */
.hero {position: relative; z-index: 0; display: flex; flex-direction: column; min-height: 452px; padding: 34px 36px 22px; box-sizing: border-box; color: #FFFFFF;}
.hero .band {position: absolute; z-index: -1; inset: 0; border-radius: 22px; background: var(--midnight); box-shadow: var(--shadow);}
.hero .title {font-size: 2.4rem; font-weight: 600; letter-spacing: -.03em; line-height: 1.12; margin: 0 0 14px; padding: 0; text-wrap: balance;}
.hero p {max-width: 37rem; margin: 0 0 22px; color: #C5CDDC; line-height: 1.55;} .hero .strip {margin-top: auto;}
.hours {display: grid; grid-template-columns: repeat(24, 1fr); gap: 4px; height: 176px;}
.hours .bar, .hours .note {transition: opacity .25s;} .hours.reading .bar {opacity: .5;} .hours.reading .on .bar {opacity: 1;}
.hours .bar {position: absolute; left: 0; right: 0; background: var(--daylight);}
.hours .up {bottom: 40px; border-radius: 3px 3px 0 0; transform-origin: bottom;}
.hours .down {top: 136px; border-radius: 0 0 3px 3px; background: #FF7B68; transform-origin: top;}
.hours .zero {position: absolute; left: 0; right: 0; top: 135px; height: 1px; background: #46557A;}
.hours .note {position: absolute; left: 0; bottom: 50px; width: 23%; font-size: .92rem; line-height: 1.35; color: #FFA698; font-weight: 600;}
.hours .note.day {left: 25%; bottom: auto; top: 6px; width: auto; color: var(--daylight);} .hours.reading .note.day {opacity: 0;}
.ticks {display: grid; grid-template-columns: repeat(24, 1fr); gap: 4px; font-size: .78rem; color: #AEBBD0; margin-top: 2px;} .ticks span {white-space: nowrap;}

/* ---------- Reading a chart one step at a time: a small bar with the numbers glides along its top (see READ_JS) ---------- */
.read {position: relative; touch-action: pan-y;} .read:focus {outline: none;} .read:focus-visible {outline: 2px solid var(--night); outline-offset: 6px; border-radius: 6px;}
.hours.read:focus-visible {outline-color: #FFFFFF;} .read .step {position: relative;} .read .tip {display: none;}
.read .readout {position: absolute; z-index: 2; left: 0; top: 0; padding: 7px 14px; border-radius: 8px; background: var(--midnight); color: #C5CDDC; font-size: .84rem; line-height: 1.4;
                white-space: nowrap; font-variant-numeric: tabular-nums; pointer-events: none; opacity: 0; transition: transform .38s cubic-bezier(.25, .8, .2, 1), opacity .2s;}
.read.reading .readout {opacity: 1;} .read .readout b {font-weight: 600; color: #FFFFFF;} .read .readout > * {margin-right: 14px;} .read .readout > :last-child {margin-right: 0;}
.hours .readout {background: #FFFFFF; color: var(--quiet); font-size: .92rem;} .hours .readout b {color: var(--ink);} .hours .readout b.bad {color: var(--loss);}
.line svg {display: block; width: 100%; height: auto; overflow: visible;} .line .step {position: absolute; top: 0; bottom: 0;}
.line .dot {transition: r .2s;} .line text {font-size: 12px; fill: var(--quiet);} .line text.value {font-size: 13px; font-weight: 600; fill: var(--ink); transition: opacity .2s;} .line.reading text.value {opacity: 0;}
.line .step::after {content: ""; position: absolute; left: 50%; top: var(--at); width: 15px; height: 15px; margin: -7.5px; border-radius: 50%; background: var(--night); box-shadow: 0 0 0 3px #FFFFFF; opacity: 0; transition: opacity .2s;}
.line .step.on::after {opacity: 1;}

/* ---------- Our plan, in blue ---------- */
.st-key-tile-gain {background: var(--night);} .gain {display: flex; flex-direction: column; justify-content: space-between; gap: 14px; color: #DCE7F3; font-size: .84rem; line-height: 1.5;}
.gain .huge {font-size: 2.9rem; font-weight: 600; letter-spacing: -.035em; line-height: 1.12; color: #FFFFFF; margin-bottom: 4px;} .gain b {font-size: 1.1rem; font-weight: 600; color: #FFFFFF;}
.lift {display: flex; flex-direction: column; justify-content: space-between; gap: 8px;}

/* ---------- What if: the bar slides to the new result, and a grey block stays where it was on the cost sheet ---------- */
.st-key-tile-what > [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"] {gap: 14px;}
.st-key-tile-what [data-testid="stColumn"] [data-testid="stVerticalBlock"] {gap: 9px;}
.st-key-tile-what [data-testid="stButtonGroup"] [role="radiogroup"], .st-key-tile-what [data-testid="stButtonGroup"] > div:last-child {width: fit-content; padding: 4px; border-radius: 11px; background: var(--page); gap: 0 !important;}
.st-key-tile-what [data-testid="stButtonGroup"] button {min-height: 0; height: 32px; padding: 0 15px; margin: 0 !important; border: 0 !important; border-radius: 8px !important; background: transparent; color: var(--quiet); transition: background-color .3s, color .3s, box-shadow .3s !important;}
.st-key-tile-what [data-testid="stButtonGroup"] button:is([aria-checked="true"], [kind="segmented_controlActive"]) {background: #FFFFFF; color: var(--night); font-weight: 600; box-shadow: 0 1px 3px rgba(15, 28, 58, .18);}
.plans {--slide: .9s cubic-bezier(.45, .05, .15, 1);}
.plan {display: grid; grid-template-columns: 198px minmax(0, 1fr) 106px; column-gap: 16px; align-items: center; height: 58px; outline: none;}
.plan.head {height: 24px;} .plan:focus-visible {box-shadow: 0 0 0 2px var(--night); border-radius: 6px;}
.plan .name, .plan .result {position: relative; font-size: .92rem; line-height: 20px; color: var(--quiet); white-space: nowrap;}
.plan .result {text-align: right; font-variant-numeric: tabular-nums;} .plan.ours .name, .plan.ours .result {font-weight: 600; color: var(--ink);}
.plan .under {position: absolute; top: 100%; left: 0; font-size: .78rem; font-weight: 400; line-height: 17px; color: var(--quiet); transition: opacity .3s;}
.plan .result .under {left: auto; right: 0; font-weight: 500; color: var(--loss); opacity: 0; transition: opacity .5s;} .plan.moved .result .under {opacity: 1;}
.plan .spread {opacity: 0;} .plan:is(:hover, :focus) :is(.spread, .reach) {opacity: 1 !important;} .plan:is(:hover, :focus) .tag {opacity: 0;}
.plan .bars {position: relative; height: 100%;} .plan .bars i {position: absolute; top: 50%; transform: translateY(-50%);}
.plan .bars .zero {top: 0; height: 100%; width: 1.5px; background: var(--ink); transform: translateX(-50%);}
.plan .bars .was {height: 34px; border-radius: 6px; background: #DCE2E9; opacity: 0; transition: opacity .5s;} .plan.moved .bars .was {opacity: 1;}
.plan .bars .bar {height: 19px; border-radius: 6px; background: #9DB5CE; transition: left var(--slide), right var(--slide), background var(--slide);}
.plan .bars .bar.loss {background: #E5A79F;} .plan.ours .bars .bar {background: var(--night);} .plan.ours .bars .bar.loss {background: var(--loss);}
.plan .bars .reach {height: 2px; background: var(--ink); opacity: 0; transition: opacity .3s, left var(--slide), right var(--slide);}
.plan .stop {position: absolute; bottom: 5px; transform: translateX(-50%); font-size: .78rem; color: var(--quiet); white-space: nowrap;}
.plans .foot {display: grid; margin-top: 8px; font-size: .84rem; color: var(--quiet);} .plans .foot > * {grid-area: 1 / 1; transition: opacity .5s;}
.plans .key {opacity: 0;} .plans.moved .key {opacity: 1;} .plans.moved .hint {opacity: 0;} .plans .key span {margin-right: 24px;}
.plans .key i, .city i.square {display: inline-block; width: 11px; height: 11px; border-radius: 2px; margin-right: 7px; box-sizing: border-box;}
.plans .key .was {background: #DCE2E9;} .plans .key .bar {background: var(--night); transition: background .5s;} .plans .key .bar.loss {background: var(--loss);}
/* Texts that take turns: all of them lie in the same spot, so the tile never changes size, and one fades into the next. */
.turns {display: grid;} .turns > * {grid-area: 1 / 1; opacity: 0; visibility: hidden; transition: opacity .22s ease-in, visibility 0s .22s;}
.turns > .on {opacity: 1; visibility: visible; transition: opacity .45s ease-out .2s, visibility 0s .2s;}
.finding {margin-top: 4px; font-size: .92rem; line-height: 1.4; color: var(--quiet);}
.means {font-size: .84rem; line-height: 1.45; color: var(--quiet);} .means b {display: block; font-weight: 600; color: var(--loss);}

/* ---------- The cities. The one you point at, tap or tab to grows, and the other three give up the space. ----------
   Its squares move to the corner and the money appears below. Each tile measures itself (cqw, cqh), so everything shrinks smoothly.
   --open goes from 0 to 1 as a city opens. Every place and size below is worked out from it, so all parts move in step. */
@property --open {syntax: "<number>"; inherits: true; initial-value: 0;}
.cities {display: grid; box-sizing: border-box; grid-template: 1fr 1fr / 1fr 1fr; gap: 18px; min-height: 520px; --move: .75s cubic-bezier(.35, .12, .1, 1); transition: grid-template-columns var(--move) 60ms, grid-template-rows var(--move) 60ms;}
.cities:has(.city:nth-child(1):is(:hover, :focus)) {grid-template: 1.9fr 1fr / 2fr 1fr;} .cities:has(.city:nth-child(2):is(:hover, :focus)) {grid-template: 1.9fr 1fr / 1fr 2fr;}
.cities:has(.city:nth-child(3):is(:hover, :focus)) {grid-template: 1fr 1.9fr / 2fr 1fr;} .cities:has(.city:nth-child(4):is(:hover, :focus)) {grid-template: 1fr 1.9fr / 1fr 2fr;}
.city {position: relative; overflow: hidden; container-type: size; box-sizing: border-box; padding: 20px 22px; border-radius: 22px; background: #FFFFFF; box-shadow: var(--shadow); cursor: default; outline: none; white-space: nowrap;
       --open: 0; transition: --open var(--move) 60ms, box-shadow var(--move) 60ms; --wide: max(0px, min(100cqw, (100cqh - 112px) * 2.07));}
.city:is(:hover, :focus) {--open: 1; box-shadow: 0 2px 4px rgba(15, 28, 58, .08), 0 16px 38px rgba(15, 28, 58, .13);} .city:focus-visible {box-shadow: 0 0 0 2.5px var(--night);}
.city .top {display: flex; justify-content: space-between; gap: 6px; height: 22px; font-size: clamp(.72rem, 7cqw, .875rem); color: var(--quiet);}
.city .word {font-weight: 600;} .city .bad {color: var(--loss);} .city .good {color: var(--night);}
.city .value {height: 46px; line-height: 44px; font-size: clamp(1.2rem, 12.6cqw, 1.6rem); font-weight: 600; color: var(--ink);} .city .unit {font-size: clamp(.68rem, 6.4cqw, .8rem); font-weight: 400; color: var(--quiet);}
.city svg {position: absolute; left: calc(22px + var(--open) * (100cqw - 118px)); top: calc(90px - 44px * var(--open)); width: calc(var(--wide) * (1 - var(--open)) + 118px * var(--open)); height: auto; overflow: visible;}
.city .gap {position: absolute; left: 22px; top: calc((102px + var(--wide) * .483) * (1 - var(--open)) + 107px * var(--open)); font-size: clamp(.78rem, 7.2cqw, .92rem); font-weight: 600; line-height: 20px; color: var(--ink);}
.city i.square {margin-right: 8px;} .city .spare {background: var(--night);} .city .missing {border: 1.5px solid var(--loss); background: #FBEFED;}
.city .needs {margin-left: 6px; font-weight: 400; color: var(--quiet);}
.city .more {position: absolute; top: 140px; left: 22px; width: max(180px, 100cqw); font-size: .84rem; line-height: 1.7; color: var(--quiet); white-space: normal;}
.city .more, .city .needs {opacity: 0; transition: opacity .15s;} .city:is(:hover, :focus) :is(.more, .needs) {opacity: 1; transition: opacity .4s .3s;}
.city .more b {font-weight: 600; color: var(--ink);} .city .more b.bad {color: var(--loss);} .city .row {display: flex; justify-content: space-between;} .city .chance {font-size: .78rem; white-space: nowrap;}
.city .more .next-step {margin: 10px 0 0; font-size: .84rem; line-height: 1.45; color: var(--ink);}
.city .now, .city .pays {display: inline-block; width: 10px; height: 10px; border-radius: 50%; box-sizing: border-box; margin-right: 7px;}
.city .now {border: 2px solid var(--quiet); background: #FFFFFF;} .city .pays {background: var(--night);} .city .pays.bad {background: var(--loss);}
.city .track {position: relative; height: 12px; margin: 8px 5px 6px;} .city .track * {position: absolute; margin: 0;}
.city .track .base {left: 0; right: 0; top: 5.5px; height: 1px; background: #D5DAE0;} .city .track .zero {top: -1px; width: 1.5px; height: 14px; background: var(--ink);}
.city .track .range {top: 4.5px; height: 3px; border-radius: 2px; background: #9DB5CE;} .city .track .range.bad {background: #E5A79F;} .city .track .now, .city .track .pays {top: 1px; transform: translateX(-50%);}

/* ---------- The small tiles: four numbers that would change the answer, next month, and the data chat ---------- */
.numbers {display: grid; grid-template-columns: 1fr 1fr; gap: 18px;}
.number {padding: 20px 22px; border-radius: 22px; background: #FFFFFF; box-shadow: var(--shadow); font-size: .84rem; line-height: 1.5; color: var(--quiet);}
.number .big {font-size: 1.7rem; font-weight: 600; letter-spacing: -.02em; line-height: 1.25; margin: 2px 0 6px; color: var(--ink);} .number .unit {font-size: .8rem; font-weight: 400; letter-spacing: 0; color: var(--quiet);}
.next-weeks {display: flex; flex-direction: column; justify-content: space-between; gap: 10px;}
.st-key-tile-ask {background: var(--midnight);} .ask-tile {display: flex; flex-direction: column; gap: 11px;} .ask-tile .tile-title {color: #FFFFFF;} .ask-tile .tile-note {color: #AEBBD0;}
.ask-tile a, .ask-tile a:hover, .ask-tile a:visited {display: flex; justify-content: space-between; align-items: center; gap: 10px; padding: 11px 14px; border-radius: 12px; background: #1B2947; color: #E3E9F2 !important; font-size: .84rem; line-height: 1.4;
    text-decoration: none !important; transition: background .3s;} .ask-tile a:hover {background: #2A3C66;} .ask-tile a:focus-visible {outline: 2px solid #FFFFFF; outline-offset: 2px;}
.ask-tile a.own, .ask-tile a.own:hover, .ask-tile a.own:visited {margin-top: auto; background: #FFFFFF; color: var(--quiet) !important;} .ask-tile a.own span {color: var(--night); font-size: 1.1rem; line-height: 1; transition: transform .35s;} .ask-tile a.own:hover span {transform: translateX(4px);}
.footnotes {padding: 4px 8px 0; font-size: .84rem; line-height: 1.6; color: var(--quiet);}
.st-key-readouts, .st-key-count-numbers {position: absolute;}  /* take no room */

/* ---------- Tablets and small windows: bigger tiles, two to a row ---------- */
@media (max-width: 1179px) {
  .next-weeks .line text {font-size: 17px;}  /* the drawing shrinks with its tile, so its words start bigger */
  .st-key-bento > :has(> .st-key-tile-main), .st-key-bento > :has(> .st-key-tile-what), .st-key-bento > :has(> .st-key-tile-cities), .st-key-bento > :has(> .st-key-tile-ask) {grid-column: span 12; grid-row: auto;}
  .st-key-bento > :has(> .st-key-tile-gain), .st-key-bento > :has(> .st-key-tile-lift), .st-key-bento > :has(> .st-key-tile-next-weeks), .st-key-bento > :has(> .st-key-tile-small) {grid-column: span 6;}
}
/* ---------- Phones: one column. A city shows its squares on the right, and opens downwards ---------- */
@media (max-width: 640px) {
  .st-key-bento {gap: 14px !important;} .st-key-bento > * {grid-column: span 12 !important;}
  [class*="st-key-tile-"] {padding: 20px 18px; border-radius: 18px;} .st-key-tile-main, .st-key-tile-cities, .st-key-tile-small {padding: 0;}
  .hero {min-height: 0; padding: 26px 18px 18px;} .hero .band {border-radius: 18px;} .hero .title {font-size: 1.7rem;} .hours, .ticks {gap: 2px;}
  .hours .readout {font-size: .8rem; padding: 6px 10px;} .hours .readout > * {margin-right: 9px;} .hours .note {font-size: .78rem; width: 25%;} .ticks .minor {visibility: hidden;}
  .read:not(.hours) .readout {font-size: .78rem; padding: 6px 10px;} .read .readout > * {margin-right: 10px;}
  .gain .huge {font-size: 2.5rem;}
  .cities, .cities:has(.city:hover), .cities:has(.city:focus) {display: flex !important; flex-direction: column; gap: 14px; min-height: 0;}
  .city {flex: none; height: 134px; padding: 18px; border-radius: 18px; transition: height var(--move), box-shadow var(--move);} .city:is(:hover, :focus) {height: 322px;}
  .city .top {font-size: .875rem;} .city .value {font-size: 1.6rem;} .city .unit {font-size: .8rem;}
  .city svg {left: calc(100% - 18px - 130px); top: 50px; width: 130px;} .city .gap {left: 18px; top: 86px;} .city .gap .needs {display: block; margin: 0 0 0 19px;} .city .more {left: 18px; top: 140px;}
  .plans {display: flex; flex-direction: column;} .plan {order: 2;} .plan.head {order: 0;} .plan.ours {order: 1;} .plans .foot {order: 3;}  /* our plan first, next to the buttons */
  .plan {grid-template: "name result" 40px "bars bars" 34px / minmax(0, 1fr) auto; height: auto; gap: 2px 8px; margin-bottom: 14px; align-items: start;}
  .plan .bars {grid-area: bars;} .plan .result {grid-area: result;} .plan .name, .plan .result {font-size: .86rem;}
  .plan.head {grid-template: "bars bars" 22px / minmax(0, 1fr) auto; margin: 0;} .plan.head > span:empty {display: none;} .plan .stop {transform: translateX(calc(-100% + 24px));}
  .numbers {gap: 14px;} .number {padding: 16px 16px; border-radius: 18px;}
}
@media (prefers-reduced-motion: reduce) {.plan *, .turns > *, .plans *, .cities, .city, .city *, .read * {transition: none !important;}}
</style>
"""


def lakh(value):
    return f"{rupees(value / 1e5, 2)} lakh"


def clock(hour):
    return f"{hour % 12 or 12} {'AM' if hour < 12 else 'PM'}"


def tile(name, html):
    with st.container(key=f"tile-{name}"):
        st.markdown(html, unsafe_allow_html=True)


# ---------- The answer and the 24 hours ----------

def hero(title, text, hours, night_note, day_note):
    """The biggest tile: the answer, and one bar for each hour of the day. The question is in opening.py.

    hours: {hour: (margin per order, orders)}. Hours with no orders are left empty.
    """
    tallest = max(margin for margin, _ in hours.values())
    bars = []
    for hour in range(24):
        if hour not in hours:
            bars.append(f'<div class="step"><div class="tip"><b>{clock(hour)}</b><span>no orders</span></div></div>')
            continue
        margin, orders = hours[hour]
        size = max(3, abs(margin) / tallest * 92)
        bars.append(f'<div class="step"><div class="tip"><b>{clock(hour)}</b><span><b{" class=bad" if margin < 0 else ""}>{rupees(margin, 2)}</b> per order</span>'
                    f'<span><b>{orders:,}</b> orders</span></div>'
                    f'<div class="bar {"up" if margin >= 0 else "down"}" style="height:{size:.0f}px"></div></div>')
    ticks = "".join(f'<span style="grid-column:{h + 1}"{" class=minor" if h in (4, 9, 15, 21) else ""}>{clock(h)}</span>'
                    for h in (0, 4, 6, 9, 12, 15, 18, 21))
    description = f"Margin per order for each hour of the day. {night_note}. {day_note}."
    tile("main", f'<div class="hero"><div class="band"></div><h1 class="title">{title}</h1><p>{text}</p>'
                 f'<div class="strip"><div class="hours read" role="img" aria-label="{description}">{"".join(bars)}<div class="zero"></div>'
                 f'<div class="note">{night_note}</div><div class="note day">{day_note}</div><div class="readout"></div></div><div class="ticks">{ticks}</div></div></div>')


def gain(ours, today):
    """Our plan in one number. ours: (middle, low, high) in rupees; today: what nights made as they are."""
    tile("gain", f'<div class="gain"><span>Our plan: Bengaluru and Mumbai, everyone pays</span><div><div class="huge">{lakh(ours[0])}</div>'
                 f'made over 8 weeks. The 95% range is {rupees(ours[1] / 1e5, 2)} to {lakh(ours[2])}.</div><span>Instead of losing <b>{lakh(-today)}</b></span></div>')


# ---------- Two small line charts ----------

def _line(width, height, points, drawing, label):
    """A drawing with one reading step for each point. points: (x, y, tip), in the drawing's own units."""
    gap = min(b[0] - a[0] for a, b in zip(points, points[1:]))
    steps = "".join(f'<div class="step" style="left:{100 * (x - gap / 2) / width:.2f}%;width:{100 * gap / width:.2f}%;--at:{100 * y / height:.2f}%"><div class="tip">{tip}</div></div>'
                    for x, y, tip in points)
    return f'<div class="line read" role="img" aria-label="{label}"><svg viewBox="0 0 {width} {height}">{drawing}</svg>{steps}<div class="readout"></div></div>'


def _stroke(x1, y1, x2, y2, colour, thick=1):
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{colour}" stroke-width="{thick}" stroke-linecap="round"/>'


def _path(spots, dash=""):
    """A blue line through the spots."""
    route = " ".join(f"{x:.1f},{y:.1f}" for x, y in spots)
    return f'<polyline points="{route}" fill="none" stroke="{NIGHT}" stroke-width="2.5" stroke-dasharray="{dash}"/>'


def _dots(spots):
    return "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="{NIGHT}" stroke="#FFFFFF" stroke-width="2"/>' for x, y in spots)


def _text(x, y, words, anchor="middle", kind=""):
    return f'<text x="{x:.0f}" y="{y:.0f}" text-anchor="{anchor}" class="{kind}">{words}</text>'


def percent(value):
    """One decimal, with a real minus sign, and no "-0.0"."""
    return f"{0 if abs(value) < 0.05 else value:.1f}".replace("-", "\u2212")


def lift(weekly):
    """Extra night orders from free delivery, week by week, with the 95% range."""
    width, height = 354, 152
    x = lambda week: 14 + (width - 34) * (week - 1) / 7
    y = lambda value: 126 - 84 * (value + 10) / 60
    spots = [(x(w["week"]), y(w["lift"])) for w in weekly]
    first, last = weekly[0], weekly[-1]
    drawing = (_stroke(2, y(0), width - 2, y(0), "#59616B")
               + "".join(_stroke(x(w["week"]), y(w["low"]), x(w["week"]), y(w["high"]), "#9DB5CE", 2.5) for w in weekly)
               + _path(spots) + _dots(spots)
               + _text(x(1) + 12, y(first["high"]) + 5, percent(first["lift"]) + "%", "start", "value") + _text(x(8), y(last["high"]) - 8, percent(last["lift"]) + "%", kind="value")
               + _text(x(1), height - 4, "1") + _text(width / 2, height - 4, "Week since launch") + _text(x(8), height - 4, "8"))
    tips = [f"<b>Week {w['week']}</b><b>{percent(w['lift'])}%</b><span>95% range {percent(w['low'])} to {percent(w['high'])}%</span>" for w in weekly]
    gone = last["low"] <= 0 <= last["high"]
    title = f"Free delivery's lift was gone by week {last['week']}" if gone else f"Free delivery still lifted orders in week {last['week']}"
    chart = _line(width, height, [(*spot, tip) for spot, tip in zip(spots, tips)], drawing, title)
    tile("lift", f'<div class="lift"><div class="tile-title">{title}</div>{chart}</div>')


def next_weeks(actual, predicted, miss):
    """Eight weeks of night orders and the forecast for the next four, with its 95% range."""
    width, height = 460, 272
    x = lambda week: 40 + (width - 56) * (week - 1) / 11
    y = lambda value: height - 26 - (height - 74) * value / 4400
    past = [(x(i + 1), y(v)) for i, v in enumerate(actual)]
    ahead = [(x(i + 9), y(v)) for i, v in enumerate(predicted)]
    top, bottom = y(predicted[0] * (1 + miss)), y(predicted[0] * (1 - miss))
    drawing = ("".join(_stroke(40, y(v), width - 8, y(v), "#59616B" if v == 0 else "#E3E7EC") + _text(32, y(v) + 4, f"{v:,}", "end") for v in (0, 2000, 4000))
               + f'<rect x="{x(9):.1f}" width="{x(12) - x(9):.1f}" y="{top:.1f}" height="{bottom - top:.1f}" fill="#C9D7E6" rx="2"/>'
               + _path(past) + _dots(past) + _path(ahead, "7 5")
               + _text(x(4.5), height - 5, "Weeks 1 to 8") + _text(x(10.5), height - 5, "Next 4 weeks"))
    tips = [f"<b>Week {i + 1}</b><span><b>{v:,}</b> orders</span>" for i, v in enumerate(actual)]
    tips += [f"<b>Week {i + 9}</b><span>about <b>{v:,}</b></span><span>{v * (1 - miss):,.0f} to {v * (1 + miss):,.0f}</span>" for i, v in enumerate(predicted)]
    title = f"Expect about {round(predicted[0], -2):,.0f} night orders a week"
    chart = _line(width, height, [(*spot, tip) for spot, tip in zip(past + ahead, tips)], drawing, title)
    tile("next-weeks", f'<div class="next-weeks"><div><div class="tile-title">{title}</div><div class="tile-note">If nothing changes. The band is the 95% range.</div></div>{chart}</div>')


READ_JS = """
// Point at, tap or drag along a chart, or use the arrow keys, to read it one step at a time.
export default function () {
  let chart = null, reading = null;                          // the chart being read, and which step
  const hide = () => { chart?.classList.remove("reading"); chart?.querySelector(".on")?.classList.remove("on"); chart = reading = null; };

  const show = (box, index) => {
    if (box !== chart) hide();
    if (index === reading) return;
    const steps = [...box.querySelectorAll(".step")], step = steps[index], tip = step.querySelector(".tip"), readout = box.querySelector(".readout");
    const first = reading === null;
    chart = box; reading = index;
    steps.forEach(s => s.classList.toggle("on", s === step));
    readout.innerHTML = tip.innerHTML;
    // It runs along the top of the chart, above the step, and never past the chart's edges.
    const centre = step.offsetLeft + step.offsetWidth / 2 - readout.offsetWidth / 2;
    if (first) readout.style.transition = "none";            // appear in place, then glide from there
    readout.style.transform = `translateX(${Math.max(0, Math.min(centre, box.clientWidth - readout.offsetWidth))}px)`;
    if (first) { readout.offsetWidth; readout.style.transition = ""; }
    box.classList.add("reading");
    box.setAttribute("aria-valuenow", index);
    box.setAttribute("aria-valuetext", [...tip.children].map(part => part.textContent).join(", "));
  };

  const point = event => {
    const box = event.target.closest?.(".read");
    if (!box) { if (event.pointerType === "mouse" || event.type === "pointerdown") hide(); return; }
    const away = [...box.querySelectorAll(".step")].map(step => { const r = step.getBoundingClientRect(); return Math.abs(event.clientX - r.left - r.width / 2); });
    show(box, away.indexOf(Math.min(...away)));
  };
  const keys = event => {
    const box = event.target, move = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
    if (!box.matches?.(".read")) return;
    if (event.key === "Escape") hide();
    if (!move) return;
    event.preventDefault();
    const count = box.querySelectorAll(".step").length, from = box === chart ? reading : move > 0 ? -1 : count;
    show(box, (from + move + count) % count);
  };
  const focus = event => { if (event.target.matches?.(".read:focus-visible") && event.target !== chart) show(event.target, 0); };
  const blur = event => { if (event.target === chart) hide(); };   // not when another chart is already being read
  const leave = event => { if (event.pointerType === "mouse") hide(); };

  const prepare = setInterval(() => {                        // the charts can arrive a moment after this code
    const boxes = [...document.querySelectorAll(".read")];
    if (boxes.length < 3) return;
    clearInterval(prepare);
    boxes.forEach(box => Object.entries({ tabindex: 0, role: "slider", "aria-valuemin": 0, "aria-valuemax": box.querySelectorAll(".step").length - 1, "aria-valuenow": 0 })
      .forEach(([name, value]) => box.setAttribute(name, value)));
  }, 100);
  const events = { pointermove: point, pointerdown: point, keydown: keys, focusin: focus, focusout: blur };
  Object.entries(events).forEach(([name, run]) => document.addEventListener(name, run));
  document.documentElement.addEventListener("pointerleave", leave);
  return () => {
    clearInterval(prepare);
    Object.entries(events).forEach(([name, run]) => document.removeEventListener(name, run));
    document.documentElement.removeEventListener("pointerleave", leave);
  };
}
"""
_readouts = st.components.v2.component("zippto_readouts", js=READ_JS, isolate_styles=False)


# ---------- What if refunds and discounts cost more ----------

def plans(rows, lowest, highest):
    """One bar for each plan, on one scale that never changes, so a longer bar always means more money.

    rows: (name, now, before, ours). now is (middle, low, high) in rupees; before is the result on the cost sheet.
    """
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
            f'<div class="foot"><div class="hint">Point at or tap a plan for its 95% range.</div><div class="key"><span><i class="was"></i>On the cost sheet</span><span><i class="bar{ours_now}"></i>With your choice</span></div></div></div>')


def turns(texts, chosen, kind):
    """All the texts a spot can show, stacked, with the chosen one visible. Screen readers get only that one.

    kind is "finding" for what the chart shows or "means" for an explanation.
    """
    return f'<div class="turns {kind}">' + "".join(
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


def bring_to_life():
    """The two scripts behind the tiles: reading a chart step by step, and numbers that count. Call it once, after the tiles."""
    _readouts(key="readouts")
    _count(key="count-numbers")


# ---------- The cities ----------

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
    enough = gets >= needs
    at = lambda value: f"{100 * (value - lowest) / (highest - lowest):.1f}%"
    bad = lambda value: "bad" if value < 0 else ""
    return (
        f'<div class="city" tabindex="0"><div class="top"><span>{name}</span><span class="word {tone}">{word}</span></div>'
        f'<div class="value">{gets:.1f} <span class="unit">orders a night</span></div>{squares(gets, needs)}'
        f'<div class="gap"><i class="square {"spare" if enough else "missing"}"></i>{gap} {"to spare" if enough else "short"} <span class="needs">needs {needs:.1f}</span></div>'
        f'<div class="more"><div>Night margin over 8 weeks</div>'
        f'<div class="row"><span><i class="now"></i>Now</span><b class="{bad(money["as_is"])}">{rupees(money["as_is"])}</b></div>'
        f'<div class="row"><span><i class="pays {bad(money["pays"])}"></i>If everyone pays</span><b class="{bad(money["pays"])}">{rupees(money["pays"])}</b></div>'
        f'<div class="track"><i class="base"></i><i class="zero" style="left:{at(0)}"></i>'
        f'<i class="range {bad(money["pays"])}" style="left:{at(money["low"])};right:calc(100% - {at(money["high"])})"></i>'
        f'<i class="now" style="left:{at(money["as_is"])}"></i><i class="pays {bad(money["pays"])}" style="left:{at(money["pays"])}"></i></div>'
        f'<div class="chance">95% range {rupees(money["low"])} to {rupees(money["high"])}</div><p class="next-step">{advice}</p></div></div>')


def cities(finding, tiles):
    """Four tiles, two by two. The finding is for screen readers; everyone else sees it in the squares."""
    tile("cities", f'<div class="cities" role="group" aria-label="{finding}">{"".join(tiles)}</div>')


# ---------- The small tiles ----------

def numbers(items):
    """The numbers that would change the decision: (what, number, unit, why)."""
    tile("small", '<div class="numbers">' + "".join(
        f'<div class="number">{what}<div class="big">{number} <span class="unit">{unit}</span></div>{why}</div>' for what, number, unit, why in items) + "</div>")


def ask(questions):
    """The data chat in small. Each question opens the chat page and asks itself there (see navigation.py)."""
    tile("ask", '<div class="ask-tile"><div class="tile-title">Ask the data</div><div class="tile-note">Every answer shows the query behind it.</div>'
         + "".join(f'<a class="go" href="#ask" target="_self">{question}</a>' for question in questions)
         + '<a class="go own" href="#ask" target="_self">Type your own question <span>\u2192</span></a></div>')


def footnotes(text):
    st.markdown(f'<div class="footnotes">{text}</div>', unsafe_allow_html=True)
