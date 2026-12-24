"""The bar charts on the Explore page. When a filter changes, every bar slides to its new place.

A chart always has the same parts in the same order. A week or night that the filters leave out folds away instead of being
removed. That is what lets the browser slide a bar, where a new chart would have to be drawn from nothing.
"""
from datetime import timedelta
from math import floor, log10

from charts import COST, DAY, LOSS, NIGHT, rupees
from metrics import BANDS

STYLE = """
<style>
.glide {--slide: .9s cubic-bezier(.45, .05, .15, 1); --head: 44px; --foot: 30px; --names: 9px; --axis: 0px; --bar: 56%; height: 280px; box-sizing: border-box; margin: 10px 0 6px;}
.glide .slots {display: flex; box-sizing: border-box; height: calc(100% - var(--foot)); padding-top: var(--head); margin-left: var(--axis);}
.glide .step {flex: 1 1 0; min-width: 0; transition: flex-grow var(--slide), opacity .5s;} .glide .step.folded {flex-grow: 0; opacity: 0;}
.glide .bar {position: absolute; left: 50%; width: min(var(--bar), 88px); transform: translateX(-50%); border-radius: 4px; transition: top var(--slide), bottom var(--slide), background-color var(--slide), opacity .25s;}
.glide .bar.top {border-bottom: 2px solid #FFFFFF; box-sizing: border-box;} .glide .bar.gone {opacity: 0 !important;}
.glide.reading .bar {opacity: .45;} .glide.reading .on .bar {opacity: 1;}
.glide .val {position: absolute; left: 50%; transform: translate(-50%, calc(-100% - 5px)); font-size: .84rem; font-weight: 500; white-space: nowrap; color: var(--ink); font-variant-numeric: tabular-nums; transition: top var(--slide), transform var(--slide), opacity .25s;}
.glide .val.under {transform: translate(-50%, 5px);} .glide .val.none {font-weight: 400; color: var(--quiet);} .glide.reading .val {opacity: 0;}
.glide .tick {position: absolute; top: calc(100% + var(--names)); left: 50%; transform: translateX(-50%); font-size: .78rem; line-height: 1.3; text-align: center; white-space: nowrap; color: var(--quiet); transition: opacity .5s;} .glide .tick.hide {opacity: 0;}
.glide .grid {position: absolute; z-index: -1; left: 0; right: 0; top: var(--head); bottom: var(--foot);}
.glide .grid i {position: absolute; left: var(--axis); right: 0; height: 1px; background: #E9ECEF; transition: top var(--slide), opacity .5s;} .glide .grid i.zero {background: var(--quiet);} .glide .grid i.hide {opacity: 0;}
.glide .grid span {position: absolute; right: calc(100% + 9px); top: -9px; font-size: .78rem; line-height: 18px; font-style: normal; white-space: nowrap; color: var(--quiet); font-variant-numeric: tabular-nums;}
.glide {z-index: 0;} .glide.weeks {--axis: 40px; --foot: 44px; --bar: 58%;} .glide.dates {--axis: 66px; --bar: 76%; height: 250px;} .glide.dates .bar {border-radius: 2px;} .glide.bands, .glide.bridge {--foot: 64px; --names: 30px;}  /* the names sit below the numbers of the losses */
.glide-tile {margin-bottom: 1rem;}  /* Streamlit pulls whatever follows up by 1rem */ .glide-tile > .tile-note:last-child {margin-top: 10px;}
.keys {display: flex; gap: 20px; font-size: .84rem; color: var(--quiet);} .keys i {display: inline-block; width: 11px; height: 11px; border-radius: 2px; margin-right: 7px;}
@media (min-width: 901px) and (max-width: 1080px) {.st-key-explore .tile-title {min-height: 2.6em;}}  /* room for two lines, so a longer title moves nothing */
@media (max-width: 640px) {
  .st-key-explore .tile-title {min-height: 2.6em;} .glide .val, .glide .tick {font-size: .74rem;} .glide.dates {--axis: 62px;} .glide .grid span {font-size: .74rem; right: calc(100% + 6px);}
  .glide.weeks.many .step:nth-child(even) .tick {opacity: 0;} .glide.weeks .step {--bar: 70%;}
}
@media (prefers-reduced-motion: reduce) {.glide * {transition: none !important;}}
</style>
"""


def tile(title, chart, note):
    """A chart with its finding above and an explanation below. Both fade when they change (see motion.py)."""
    return f'<div class="glide-tile"><div class="tile-title fades" role="heading" aria-level="3">{title}</div>{chart}<div class="tile-note fades">{note}</div></div>'


class _Scale:
    """Turns an amount into a height. Zero is always on the chart."""

    def __init__(self, values):
        self.low, self.high = min(0, *values, 0), max(0, *values, 0)
        self.span = self.high - self.low or 1

    def at(self, value):
        return 100 * (self.high - value) / self.span if self.high or self.low else 100

    def bar(self, start, end, colour, kind=""):
        return f'<i class="bar {kind}" style="top:{self.at(max(start, end)):.2f}%;bottom:{100 - self.at(min(start, end)):.2f}%;background-color:{colour}"></i>'

    def grid(self, write=None):
        """The zero line and, with a way to write the numbers, a line at every round number. Unused lines are only hidden."""
        rough = self.span / 5
        size = 10 ** floor(log10(rough))
        step = next(size * n for n in (1, 2, 5, 10) if size * n >= rough * 0.999)
        lines = []
        for n in range(-5, 6) if write else (0,):
            hide = not self.low - 1e-9 <= n * step <= self.high + 1e-9
            lines.append(f'<i class="{"zero" if n == 0 else "hide" if hide else ""}" style="top:{min(100, max(0, self.at(n * step))):.2f}%">{f"<span>{write(n * step)}</span>" if write else ""}</i>')
        return f'<div class="grid">{"".join(lines)}</div>'


def _chart(kind, label, steps, grid):
    return f'<div class="glide {kind} read" role="img" aria-label="{label}" tabindex="0"><div class="slots">{"".join(steps)}</div>{grid}<div class="readout"></div></div>'


def _step(bars, tip, tick, folded=False, hide_tick=False):
    return f'<div class="step{" folded" if folded else ""}"><div class="tip">{tip}</div>{bars}<span class="tick{" hide" if hide_tick else ""}">{tick}</span></div>'


def _value(scale, amount, text, under):
    return f'<span class="val count{" under" if under else ""}{"" if text[-1].isdigit() else " none"}" style="top:{scale.at(amount):.2f}%">{text}</span>'


def _money(value, digits=0):
    return f'<b{" class=bad" if value < 0 else ""}>{rupees(value, digits)}</b>'


def bands(rows, chosen, label):
    """Margin per order for each part of the day. rows: hour_band, margin and orders. chosen: the filter, empty for all."""
    found = {row.hour_band: row for row in rows.itertuples()}
    scale = _Scale([row.margin for row in found.values()])
    steps = []
    for band in BANDS:
        row = found.get(band)
        margin = row.margin if row else 0
        colour = LOSS if margin < 0 else NIGHT if band == "00-04" else DAY
        tip = f"<b>{band}</b>" + (f"<span>{_money(margin, 2)} per order</span><span><b>{row.orders:,}</b> orders</span>" if row else "<span>no orders</span>")
        steps.append(_step(scale.bar(0, margin, colour) + _value(scale, margin, rupees(margin) if row else "no orders", margin < 0), tip, band, bool(chosen) and band not in chosen))
    return _chart("bands", label, steps, scale.grid())


def bridge(parts, label):
    """From what a night order brings in to what is left. parts: (name, amount), income first, then costs, then the rest."""
    empty = parts[0][1] is None
    amounts = [0 if empty else value for _, value in parts]
    levels, level = [], 0
    for i, value in enumerate(amounts):
        start = 0 if i == len(amounts) - 1 else level
        levels.append((start, start + value))
        level = start + value
    scale = _Scale([end for _, end in levels])
    steps = []
    for i, ((name, _), value, (start, end)) in enumerate(zip(parts, amounts, levels)):
        cost = 0 < i < len(parts) - 1
        colour = COST if cost else LOSS if value < 0 else NIGHT
        tip = f"<b>{name}</b><span>" + ("no night orders" if empty else f"{'takes ' if cost else ''}{_money(abs(value) if cost else value, 2)} per order") + "</span>"
        steps.append(_step(scale.bar(start, end, colour) + _value(scale, min(start, end) if value < 0 else end, "\u2013" if empty else rupees(value, 2), value < 0), tip, name.replace(" ", "<br>")))
    return _chart("bridge", label, steps, scale.grid())


def weeks(rows, every, shown, label):
    """Orders by week, nights below and days on top. every: all the weeks there are. shown: the ones the filters keep."""
    found = {(row.week_start.date(), bool(row.is_night)): row.orders for row in rows.itertuples()}
    counts = [(week, found.get((week, True), 0), found.get((week, False), 0)) for week in every]
    scale = _Scale([night + day for _, night, day in counts])
    steps = [_step(scale.bar(0, night, NIGHT) + scale.bar(night, night + day, DAY, "top" if day else "top gone"),
                   f"<b>Week of {week.day} {week:%b}</b><span>Night <b>{night:,}</b></span><span>Day <b>{day:,}</b></span>", f"{week.day}<br>{week:%b}", week not in shown)
             for week, night, day in counts]
    chart = _chart(f"weeks{' many' if len(shown) > 8 else ''}", label, steps, scale.grid(lambda v: f"{v / 1000:g}k" if abs(v) >= 1000 else f"{v:g}"))
    return f'{chart}<div class="keys"><span><i style="background-color:{NIGHT}"></i>Night</span><span><i style="background-color:{DAY}"></i>Day</span></div>'


def dates(rows, first, days, shown, at_night, label):
    """The margin of every night (or day). first and days: the whole calendar. shown: the dates the filters keep."""
    found = {row.date.date(): row for row in rows.itertuples()}
    scale = _Scale([row.total for row in found.values()])
    apart = 1 if len(shown) <= 7 else 7 if len(shown) <= 28 else 14 if len(shown) <= 56 else 28  # days between two names under the chart
    steps, place = [], 0
    for date in (first + timedelta(days=n) for n in range(days)):
        row, keep = found.get(date), date in shown
        total = row.total if row else 0
        tip = f"<b>{date:%a} {date.day} {date:%b}</b>" + (f"<span>{_money(total)}</span><span><b>{row.orders:,}</b> orders</span>" if row else "<span>no orders</span>")
        steps.append(_step(scale.bar(0, total, LOSS if total < 0 else NIGHT if at_night else DAY), tip, f"{date.day} {date:%b}", not keep, not keep or place % apart > 0))
        place += keep
    return _chart("dates", label, steps, scale.grid(rupees))
