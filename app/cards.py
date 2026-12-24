"""The look every page shares: the colours, the tiles and the spacing."""
import streamlit as st

from charts import LOSS, NIGHT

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
/* The path of the drill-down: the steps you can go back to are blue, and the one you are on is black. */
.st-key-drill-path {gap: 0 !important;} .st-key-drill-path button {min-height: 0; padding: 0;} .st-key-drill-path button p {font-size: .92rem; color: var(--night); font-weight: 600;}
.st-key-drill-path button:disabled p {color: var(--ink);} .st-key-drill-path button:not(:disabled):hover p {text-decoration: underline; text-underline-offset: 4px;}
.st-key-drill-path > * + *::before {content: "\\203A"; margin: 0 12px; color: var(--quiet);} .st-key-drill-path > * {display: flex; align-items: center;}
.st-key-drill-path {row-gap: 10px !important;} .st-key-drill-path > :has([data-testid="stSelectbox"]) {width: auto !important; min-width: 0 !important; flex: 0 0 auto !important;} .st-key-drill-path [data-testid="stSelectbox"] {width: 150px !important; min-width: 0 !important;}
.cards {display: grid; gap: 18px; margin-bottom: 1rem;}  /* Streamlit pulls whatever follows up by 1rem */
.cards.three {grid-template-columns: repeat(3, 1fr);} .cards.four {grid-template-columns: repeat(4, 1fr);}
.card {padding: 22px 24px; min-width: 0;}
.card .top {display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0 8px; font-size: .875rem; color: var(--quiet);}
.card .word {font-weight: 600; white-space: nowrap;}
.card .main {display: flex; justify-content: space-between; align-items: center; gap: 8px; margin: 8px 0 10px;}
.card .value {font-size: 1.6rem; font-weight: 600; line-height: 1.25; color: var(--ink); white-space: nowrap;}
.card .line {font-size: .84rem; line-height: 1.65; color: var(--quiet);}
.card .count {font-variant-numeric: tabular-nums;} .card b {transition: color .5s;} .card .word, .card svg {transition: opacity .5s;} .card .off {opacity: 0; visibility: hidden; transition: opacity .3s, visibility 0s .3s;}
.card b {font-weight: 600; color: var(--ink);} .card .bad, .card b.bad {color: var(--loss);} .card .good {color: var(--night);}
.cards.four .word {width: 100%;}  /* on its own line in every card, so the numbers line up */
@media (max-width: 1080px) {.block-container {padding-left: 1.75rem; padding-right: 1.75rem;}}
@media (max-width: 900px) {  /* tablets: boxes sit under each other instead of being squeezed side by side */
  .cards.four {grid-template-columns: repeat(2, 1fr);} .card svg {display: none;}
  [data-testid="stTabPanel"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"], .st-key-explore > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"], .st-key-filters [data-testid="stHorizontalBlock"] {flex-wrap: wrap;}
  [data-testid="stTabPanel"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"], .st-key-explore > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {min-width: 100% !important;}
  .st-key-filters [data-testid="stColumn"] {min-width: calc(33.3% - 11px) !important; flex: 1 1 calc(33.3% - 11px) !important;}
}
@media (max-width: 640px) {
  .block-container {padding-left: 1rem; padding-right: 1rem;}
  [data-testid="stTabPanel"] > [data-testid="stVerticalBlock"], .st-key-explore {gap: 24px !important;}
  [data-testid="stTabPanel"] [data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"]:not([class*="st-key"]), .st-key-filters, .st-key-section-ask {padding: 18px 16px; border-radius: 18px;}
  .cards.three {grid-template-columns: repeat(2, 1fr);} .cards {gap: 12px;} .card {padding: 16px 15px; border-radius: 18px;}
  .card .value {font-size: 1.25rem;} .card .line {font-size: .78rem;} .card .top {font-size: .8rem;}
  .st-key-filters [data-testid="stColumn"] {min-width: calc(50% - 8px) !important; flex: 1 1 calc(50% - 8px) !important;}
}
</style>
"""


def spark(values):
    """A small line of the weekly values. It is hidden for fewer than 3 weeks."""
    if values is None:
        return ""
    short = len(values) < 3
    if short:
        values = [0, 0, 0]
    low, high = min(values), max(values)
    points = [(4 + 76 * i / (len(values) - 1), 24 - 18 * ((v - low) / (high - low) if high > low else 0.5))
              for i, v in enumerate(values)]
    path = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    x, y = points[-1]
    return (f'<svg width="84" height="30" aria-hidden="true" class="{"off" if short else ""}"><polyline points="{path}" fill="none" stroke="{NIGHT}" '
            f'stroke-width="2" stroke-linejoin="round"/><circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="{NIGHT}"/></svg>')


def card(label, value, lines, word="", tone="", trend=None):
    """tone colours the verdict word: 'good', 'bad' or nothing. 'off' hides it but keeps its place."""
    body = "".join(f'<div class="line">{line}</div>' for line in lines)
    return (f'<div class="card"><div class="top"><span>{label}</span><span class="word {tone}">{word}</span></div>'
            f'<div class="main"><span class="value count">{value}</span>{spark(trend)}</div>{body}</div>')


def show(cards, columns):
    st.markdown(f'<div class="cards {columns}">{"".join(cards)}</div>', unsafe_allow_html=True)
