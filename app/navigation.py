"""The bar that stays at the top, and the way onward at the end of each page.

Streamlit's own tabs do the switching. This file restyles them, keeps them on screen while you scroll, and starts
every page from its top.
"""
import streamlit as st

PAGES = ["The answer", "Explore", "Experiment", "Ask the data"]
# What the link at the end of each page says: (page it goes to, why go there)
ONWARD = {"The answer": ("Explore", "Check the numbers yourself, by city, hour, week or store."),
          "Explore": ("Experiment", "See whether free delivery built a habit."),
          "Experiment": ("Ask the data", "Type your own question and see the query behind the answer."),
          "Ask the data": ("The answer", "Back to the start, and what each city should do.")}

STYLE = """
<style>
.st-key-dashboard {margin-top: -1rem;}  /* the bar starts at the very top of the window */
[data-testid="stElementContainer"]:has(.bar-style), .st-key-navigation {position: absolute;}  /* these take no room */
[data-testid="stTabs"] [role="tablist"] {position: sticky; top: 0; z-index: 5; height: 60px; align-items: center; gap: 4px; margin: 0 -14px; overflow: visible;
    background: #0C1730; box-shadow: 0 0 0 100vmax #0C1730; clip-path: inset(-100px -100vmax 0);}
[data-testid="stTab"] {height: 36px; padding: 0 14px; z-index: 1; cursor: pointer;}
[data-testid="stTab"] p {font-size: .92rem; color: #AEBBD0; transition: color .3s;}
[data-testid="stTab"]:hover p, [data-testid="stTab"][aria-selected="true"] p {color: #FFFFFF;}
[data-testid="stTab"]:focus-visible {outline: 2px solid #FFFFFF; outline-offset: -2px; border-radius: 7px; box-shadow: none;}
[data-testid="stTabs"] [role="tablist"]::after {display: none;}  /* the grey line under Streamlit's tabs */
/* The tabs' own marker is a thin blue line. Drawn as a block behind the name, it slides to the page you choose. */
[data-testid="stTab"] .react-aria-SelectionIndicator {z-index: -1; top: 0; bottom: 0; height: 100%; border-radius: 7px;
    transition: translate var(--turn), width var(--turn);}
:root {--turn: 1s cubic-bezier(.45, .05, .15, 1);}  /* how long a page change takes: change it here */
[data-testid="stMain"] {scrollbar-gutter: stable;}  /* so a short page doesn't shift sideways */
[data-testid="stTabPanel"] {padding-top: 40px;} [data-testid="stTabPanel"]:has(.hero) {padding-top: 0;}
/* Changing page: the first page's blue area rolls down from under the bar, and rolls back up when you leave. The others fade in.
   --blue is how much of the blue area was on screen. */
.page-changed [data-testid="stTabPanel"]:has(.hero) {animation: roll-down var(--turn);}
.page-changed [data-testid="stTabPanel"]:not(:has(.hero)) > div {animation: fade-in 1s ease-out;}
.left-first [data-testid="stTabPanel"]:not(:has(.hero))::before {content: ""; position: fixed; z-index: 4; left: 0; right: 0; top: 60px; height: var(--blue);
    background: #0C1730; pointer-events: none; animation: roll-up var(--turn) forwards;}
@keyframes roll-down {from {transform: translateY(calc(-1 * var(--tall)));}} @keyframes roll-up {to {transform: translateY(-100%);}}
@keyframes fade-in {from {opacity: 0; transform: translateY(12px);}}
a.next, a.next:hover, a.next:visited {display: flex; align-items: center; justify-content: space-between; gap: 24px; padding: 26px 30px; margin-bottom: 1rem; border-radius: 10px;
    background: #0C1730; color: #AEBBD0 !important; text-decoration: none !important; font-size: .92rem; line-height: 1.5; transition: background .3s;}
a.next:hover {background: #16244A;} a.next:focus-visible {outline: 2px solid #24588F; outline-offset: 3px;}
a.next b {display: block; font-size: 1.2rem; font-weight: 600; color: #FFFFFF; letter-spacing: -.01em;}
a.next .arrow {font-size: 1.5rem; color: #F0E2C2; transition: transform .35s cubic-bezier(.3, .8, .2, 1);} a.next:hover .arrow {transform: translateX(8px);}
@media (max-width: 900px) {[data-testid="stTab"] {padding: 0 10px;} [data-testid="stTabs"] [role="tablist"] {margin: 0 -10px;}}
@media (max-width: 640px) {  /* the question keeps its own line above the bar, and scrolls away */
  [data-testid="stTabs"] [role="tablist"] {height: 50px; margin: 44px -7px 0; gap: 0;}
  .left-first [data-testid="stTabPanel"]:not(:has(.hero))::before {top: 94px;}
  [data-testid="stTab"] {height: 34px; padding: 0 7px;} [data-testid="stTab"] p {font-size: .82rem;}
  .scrolled [data-testid="stHeader"] {display: none;}  /* Streamlit's own buttons would cover the last page name */
  a.next {padding: 20px;}
}
@media (prefers-reduced-motion: reduce) {.page-changed [data-testid="stTabPanel"], .page-changed [data-testid="stTabPanel"] > div {animation: none !important;} .left-first [data-testid="stTabPanel"]::before {display: none;} .react-aria-SelectionIndicator, a.next .arrow {transition: none !important;}}
</style><div class="bar-style"></div>"""

JS = """
export default function () {
  const tabs = () => [...document.querySelectorAll('[data-testid="stTab"]')];
  const page = () => document.querySelector('[data-testid="stMain"]');
  let depth = 0;                                             // how far down the open page is scrolled
  const scrolled = () => { depth = page().scrollTop; document.documentElement.classList.toggle("scrolled", depth > 30); };
  let onFirst = true, tall = 0;                               // tall: the height of the blue area while it can be seen
  const blue = new ResizeObserver(([area]) => { tall = area.target.offsetHeight || tall; });
  const changed = new MutationObserver(() => {               // a page was opened, by mouse, touch or keyboard
    const root = document.documentElement, seen = Math.max(0, tall - depth);
    root.style.setProperty("--tall", tall + "px");
    root.style.setProperty("--blue", seen + "px");
    root.classList.toggle("left-first", onFirst && seen > 0);
    root.classList.add("page-changed");
    onFirst = tabs()[0].ariaSelected === "true";
    page().scrollTop = 0;
  });
  const onward = event => {                                  // the link at the end of a page opens the page it names
    const link = event.target.closest?.("a.next"), byKeyboard = event.detail === 0;
    // After a mouse click, let go of the name, or the next key pressed (even a screenshot shortcut) puts a ring around it.
    if (!byKeyboard && event.target.closest?.('[data-testid="stTab"]')) setTimeout(() => document.activeElement.blur());
    if (!link) return;
    event.preventDefault();
    const target = tabs()[link.hash.split("-")[1]];
    target?.click();
    if (byKeyboard) target?.focus({ preventScroll: true });
    else setTimeout(() => document.activeElement.blur());
  };
  const waiting = setInterval(() => {
    if (tabs().length < 4 || !document.querySelector(".hero")) return;
    clearInterval(waiting);
    blue.observe(document.querySelector(".hero"));
    page().addEventListener("scroll", scrolled, { passive: true });
    tabs().forEach(tab => changed.observe(tab, { attributes: true, attributeFilter: ["aria-selected"] }));
  }, 50);
  document.addEventListener("click", onward, true);           // true: hear it before Streamlit stops it
  return () => { clearInterval(waiting); changed.disconnect(); blue.disconnect(); document.removeEventListener("click", onward, true); page()?.removeEventListener("scroll", scrolled); };
}
"""
_navigation = st.components.v2.component("zippto_navigation", js=JS, isolate_styles=False)


def pages():
    """The four pages, as Streamlit tabs under the bar."""
    st.markdown(STYLE, unsafe_allow_html=True)
    _navigation(key="navigation")
    return st.tabs(PAGES)


def onward(page):
    """The link at the end of a page."""
    name, why = ONWARD[page]
    st.markdown(f'<a class="next" href="#page-{PAGES.index(name)}" target="_self"><span><b>Next: {name}</b>{why}</span><span class="arrow">\u2192</span></a>', unsafe_allow_html=True)
