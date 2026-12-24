"""The look every page shares: the colours, the tiles and the spacing."""
import streamlit as st

from charts import DAY, LOSS, NIGHT

MIDNIGHT = "#0C1730"  # the darkest blue: the bar, the biggest tile and the opening
COVERS = "#7292B9"    # an order that helps pay for the store. NIGHT blue marks the ones to spare, LOSS red the missing ones
DAYLIGHT = "#F0E2C2"  # the day hours on midnight blue, kept pale so the night loss stands out
PAGE = "#E9EDF3"      # the cool grey behind the white tiles

STYLE = f"""
<style>
:root {{--midnight: {MIDNIGHT}; --night: {NIGHT}; --loss: {LOSS}; --daylight: {DAYLIGHT}; --page: {PAGE}; --ink: #16191D; --quiet: #59616B;
       --shadow: 0 1px 2px rgba(15, 28, 58, .06), 0 8px 24px rgba(15, 28, 58, .06);}}
</style>""" + """
<style>
.stApp {background: var(--page);}
.block-container {max-width: 1366px; padding: 0 3rem 3rem;}
/* Room to breathe: wide gaps between sections, small ones inside a section. A container with no key is a white tile. */
[data-testid="stTabPanel"] > [data-testid="stVerticalBlock"], .st-key-explore {gap: 32px !important;}
[data-testid="stVerticalBlock"]:has(> [data-testid="stLayoutWrapper"] > .st-key-explore) {padding: 0 !important; background: none !important; box-shadow: none !important;}  /* the layer st.fragment adds */
[data-testid="stTabPanel"] [data-testid="stHorizontalBlock"] {gap: 18px;}
[data-testid="stTabPanel"] [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"]:not([class*="st-key"]), .st-key-filters, .st-key-section-ask, .card, [data-testid="stExpander"] details {
    border: 0; border-radius: 22px; background: #FFFFFF; box-shadow: var(--shadow);}
[data-testid="stTabPanel"] [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"]:not([class*="st-key"]) {padding: 24px 26px;}
[data-testid="stExpander"] details {border-radius: 12px !important;} .st-key-filters {padding: 20px 26px 24px;} .st-key-section-ask {padding: 28px 30px 30px;}
.st-key-tile-what > [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"] {padding: 0 !important; background: none !important; box-shadow: none !important;}  /* st.fragment adds this layer */
[data-testid="stDataFrame"] {border-radius: 16px; overflow: hidden; box-shadow: var(--shadow);}
[data-testid="stTabPanel"] li {margin-bottom: .5rem;}
.st-key-filters [data-testid="stHorizontalBlock"], .st-key-section-ask [data-testid="stHorizontalBlock"] {gap: 16px !important;}
[data-testid="stHeader"] {background: transparent;}
[data-testid="stHeader"] button, [data-testid="stHeader"] a, [data-testid="stHeader"] span {color: #7F90AB !important;}
[data-testid="stToolbarActionButtonIcon"] {filter: invert(0.55);}
h3 {padding-top: 0 !important;}
/* Where the drill-down is: a box for the city, an arrow, and a box for the store. */
.st-key-drill-path {gap: 0 !important; flex-wrap: nowrap !important;} .st-key-drill-path > * {display: flex; align-items: center; flex: 0 1 auto !important; width: auto !important; min-width: 0 !important;}
.st-key-drill-path > * + *::before {content: "\\203A"; margin: 0 12px; color: var(--quiet);} .st-key-drill-path [data-testid="stSelectbox"] {width: 180px !important; min-width: 0 !important;}
.cards {display: grid; gap: 18px; margin-bottom: 1rem;}  /* Streamlit pulls whatever follows up by 1rem */
.cards.three {grid-template-columns: repeat(3, 1fr);} .cards.four {grid-template-columns: repeat(4, 1fr);}
.card {padding: 22px 24px; min-width: 0;}
.card .top {display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0 8px; font-size: .875rem; color: var(--quiet);}
.card .word {font-weight: 600; white-space: nowrap;}
.card .main {display: flex; justify-content: space-between; align-items: center; gap: 8px; margin: 8px 0 10px;}
.card .value {font-size: 1.6rem; font-weight: 600; line-height: 1.25; color: var(--ink); white-space: nowrap;}
.card .line {font-size: .84rem; line-height: 1.65; color: var(--quiet);}
.card .count {font-variant-numeric: tabular-nums;} .card b {transition: color .5s;} .card .word {transition: opacity .5s;} .card .off {opacity: 0; visibility: hidden; transition: opacity .3s, visibility 0s .3s;}
.card b {font-weight: 600; color: var(--ink);} .card .bad, .card b.bad {color: var(--loss);} .card .good {color: var(--night);}
/* A card with more to show. Pointing at it slides its number to the corner, and the breakdown takes the space below.
   The card keeps its size. --open goes from 0 to 1, and every place is worked out from it (set up in bento.py). */
.card.deep {position: relative; height: 176px; padding: 0; cursor: default; outline: none; --open: 0; --move: .65s cubic-bezier(.35, .12, .1, 1); transition: --open var(--move) 60ms, box-shadow var(--move) 60ms;}
.card.deep:is(:hover, :where(.cards:not(:hover)) :focus) {--open: 1; box-shadow: 0 2px 4px rgba(15, 28, 58, .08), 0 16px 38px rgba(15, 28, 58, .13);} .card.deep:focus-visible {box-shadow: 0 0 0 2.5px var(--night);}
.card.deep > * {position: absolute; left: 24px;} .card.deep .top {right: 24px; top: 22px; line-height: 22px; flex-wrap: nowrap; white-space: nowrap;} .card.deep .word:not(.off) {opacity: calc(1 - 3 * var(--open));}
.card.deep .value {top: calc(52px - 31px * var(--open)); left: calc(24px + var(--open) * (100% - 48px)); transform: translateX(calc(-100% * var(--open))) scale(calc(1 - .36 * var(--open))); transform-origin: 100% 0;}
.card.deep .lines {top: 101px; opacity: calc(1 - 2.2 * var(--open));}
.card.deep .pair {left: auto; right: 24px; top: 56px; width: min(150px, 40%); height: 96px; opacity: calc(1 - 2.2 * var(--open)); transform-origin: bottom; transform: scaleY(calc(1 - .25 * var(--open)));}
.card.deep .pair i {position: absolute; width: calc(50% - 5px); border-radius: 5px; transition: top .9s cubic-bezier(.45, .05, .15, 1), bottom .9s cubic-bezier(.45, .05, .15, 1), background-color .9s;} .card.deep .pair i:nth-child(2) {right: 0;}
.card.deep .pair b {position: absolute; left: -6px; right: -6px; height: 1px; background: #C9CFD7; transition: top .9s cubic-bezier(.45, .05, .15, 1);}
.card .key {display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-right: 8px; transition: background-color .9s;}
.card.deep .detail {right: 24px; top: 51px; display: grid; grid-template-columns: minmax(0, 1fr) auto auto; column-gap: 20px; opacity: calc(2.2 * var(--open) - .9); transform: translateY(calc(12px * (1 - var(--open)))); font-size: .84rem; line-height: 21px; color: var(--quiet); pointer-events: none;}
.card.deep .row {display: contents;} .card.deep .row span {white-space: nowrap;} .card.deep .row span:not(:first-child) {text-align: right; color: var(--ink); font-variant-numeric: tabular-nums;} .card.deep .row:first-child span {font-size: .78rem; line-height: 18px; color: var(--quiet) !important;}
.card.deep .own span {font-weight: 600; color: var(--ink);} .card.deep .own span.bad {color: var(--loss) !important;}
.cards-hint {margin: -4px 8px 1rem; font-size: .84rem; color: var(--quiet);}
.cards.four .word {width: 100%;}  /* on its own line in every card, so the numbers line up */
@media (max-width: 1080px) {.block-container {padding-left: 1.75rem; padding-right: 1.75rem;}}
@media (max-width: 1179px) {.cards.three {grid-template-columns: repeat(2, 1fr);}}  /* so the breakdown has room */
@media (max-width: 900px) {  /* tablets: boxes sit under each other instead of being squeezed side by side */
  .cards.four {grid-template-columns: repeat(2, 1fr);}
  [data-testid="stTabPanel"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"], .st-key-explore > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"], .st-key-filters [data-testid="stHorizontalBlock"] {flex-wrap: wrap;}
  [data-testid="stTabPanel"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"], .st-key-explore > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {min-width: 100% !important;}
  .st-key-filters [data-testid="stColumn"] {min-width: calc(33.3% - 11px) !important; flex: 1 1 calc(33.3% - 11px) !important;}
}
@media (max-width: 640px) {
  .block-container {padding-left: 1rem; padding-right: 1rem;}
  [data-testid="stTabPanel"] > [data-testid="stVerticalBlock"], .st-key-explore {gap: 24px !important;}
  [data-testid="stTabPanel"] [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"]:not([class*="st-key"]), .st-key-filters, .st-key-section-ask {padding: 18px 16px; border-radius: 18px;}
  .cards.three {grid-template-columns: 1fr;}  /* one card to a row: night and day on the right, and it opens downwards like the cities */
  .card.deep {height: calc(92px + 84px * var(--open));} .card.deep > * {left: 18px;} .card.deep .top, .card.deep .detail {right: 18px;} .card.deep .top {top: 14px;} .card.deep .detail {top: 42px;}
  .card.deep .value {top: calc(42px - 29px * var(--open)); left: calc(18px + var(--open) * (100% - 36px));} .card.deep .lines {left: auto; right: 18px; top: 38px; text-align: right;}
  .card.deep .pair, .card .key {display: none;}  /* night and day already fill the right side here */
  .cards {gap: 12px;} .card {padding: 16px 15px; border-radius: 18px;}
  .card .value {font-size: 1.25rem;} .card .line {font-size: .78rem;} .card .top {font-size: .8rem;}
  .st-key-filters [data-testid="stColumn"] {min-width: calc(50% - 8px) !important; flex: 1 1 calc(50% - 8px) !important;}
}
</style>
"""


def pair(night, day, full=0):
    """The night number next to the day number, as two bars that start at zero. full: what a whole bar stands for, such as 100%."""
    night, day = (0 if v is None or v != v else v for v in (night, day))
    low, high = min(0, night, day), max(0, night, day, full)
    at = lambda value: 100 * (high - value) / (high - low) if high > low else 100
    return '<div class="pair" aria-hidden="true">' + "".join(
        f'<i style="top:{at(max(0, value)):.2f}%;bottom:{100 - at(min(0, value)):.2f}%;background-color:{colour}"></i>'
        for value, colour in ((night, LOSS if night < 0 else NIGHT), (day, LOSS if day < 0 else DAY))) + f'<b style="top:{at(0):.2f}%"></b></div>'


def card(label, value, lines, word="", tone="", detail=None, bars=""):
    """tone colours the verdict word: 'good', 'bad' or nothing. 'off' hides it but keeps its place.

    detail is what the card shows when you point at it, tap it or tab to it: rows of (name, night, day). A name that
    starts with "=" is the card's own number: it stands out, and at the end it is the sum of the rows above it.
    bars is the picture beside the number while the card is closed (see pair).
    """
    body = "".join(f'<div class="line">{line}</div>' for line in lines)
    top = f'<div class="top"><span>{label}</span><span class="word {tone}">{word}</span></div>'
    if not detail:
        return f'<div class="card">{top}<div class="main"><span class="value count">{value}</span></div>{body}</div>'
    rows = "".join(
        f'<div class="row{" own" if name[0] == "=" else ""}"><span>{name.lstrip("=")}</span>' + "".join(
            f'<span{" class=bad" if name[0] == "=" and number[0] == chr(0x2212) else ""}>{number}</span>' for number in numbers) + "</div>"
        for name, *numbers in detail)
    return (f'<div class="card deep" tabindex="0">{top}<span class="value count">{value}</span><div class="lines">{body}</div>{bars}'
            f'<div class="detail"><div class="row"><span></span><span>Night</span><span>Day</span></div>{rows}</div></div>')


def show(cards, columns):
    st.markdown(f'<div class="cards {columns}">{"".join(cards)}</div>', unsafe_allow_html=True)
