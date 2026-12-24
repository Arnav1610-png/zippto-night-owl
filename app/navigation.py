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
.st-key-dashboard {margin-top: -1rem;}
[data-testid="stElementContainer"]:has(.bar-style), .st-key-navigation {position: absolute;}  /* these take no room */
/* A midnight tile that stays 16 pixels from the top. Its second shadow is the page's grey, so nothing shows above it while you scroll. */
[data-testid="stTabs"] [role="tablist"] {position: sticky; top: 16px; z-index: 5; height: 58px; margin-top: 16px; padding: 0 14px; align-items: center; gap: 4px; overflow: visible; border-radius: 22px;
    background: #0C1730; box-shadow: 0 8px 24px rgba(15, 28, 58, .12), 0 -12px 0 12px #E9EDF3;}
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
[data-testid="stTabPanel"] {padding-top: 26px;} [data-testid="stTabPanel"]:has(.st-key-bento) {padding-top: 18px;}
/* Changing page: the tiles of the first page settle in one after another, and the other pages fade in. */
.page-changed [data-testid="stTabPanel"]:not(:has(.st-key-bento)) > div {animation: fade-in 1s ease-out;}
.page-changed .st-key-bento > * {animation: settle .95s cubic-bezier(.2, .8, .2, 1) both;}
.page-changed .st-key-bento > :nth-child(2) {animation-delay: 0.07s;} .page-changed .st-key-bento > :nth-child(3) {animation-delay: 0.14s;} .page-changed .st-key-bento > :nth-child(4) {animation-delay: 0.21s;} .page-changed .st-key-bento > :nth-child(5) {animation-delay: 0.28s;} .page-changed .st-key-bento > :nth-child(6) {animation-delay: 0.35s;} .page-changed .st-key-bento > :nth-child(7) {animation-delay: 0.42s;} .page-changed .st-key-bento > :nth-child(8) {animation-delay: 0.49s;} .page-changed .st-key-bento > :nth-child(9) {animation-delay: 0.56s;} .page-changed .st-key-bento > :nth-child(10) {animation-delay: 0.63s;} 
.page-changed .st-key-bento > :nth-last-child(-n+2) {animation-name: appear;}  /* the last rows don't move: that would make the page longer for a moment */
@keyframes appear {from {opacity: 0;}} @keyframes fade-in {from {opacity: 0; transform: translateY(12px);}} @keyframes settle {from {opacity: 0; transform: translateY(26px) scale(.97);}}
a.next, a.next:hover, a.next:visited {display: flex; align-items: center; justify-content: space-between; gap: 24px; padding: 26px 30px; margin-bottom: 1rem; border-radius: 22px;
    background: #0C1730; color: #AEBBD0 !important; text-decoration: none !important; font-size: .92rem; line-height: 1.5; transition: background .3s;}
a.next:hover {background: #16244A;} a.next:focus-visible {outline: 2px solid #24588F; outline-offset: 3px;}
a.next b {display: block; font-size: 1.2rem; font-weight: 600; color: #FFFFFF; letter-spacing: -.01em;}
a.next .arrow {font-size: 1.5rem; color: #F0E2C2; transition: transform .35s cubic-bezier(.3, .8, .2, 1);} a.next:hover .arrow {transform: translateX(8px);}
@media (max-width: 900px) {[data-testid="stTab"] {padding: 0 10px;}}
@media (max-width: 640px) {  /* the question has its own line in the tile, and that line slides out of sight when you scroll */
  [data-testid="stTabs"] [role="tablist"] {top: -40px; height: 96px; margin-top: 12px; padding: 44px 3px 0; gap: 0; border-radius: 18px;}
  [data-testid="stTab"] {height: 34px; padding: 0 7px;} [data-testid="stTab"] p {font-size: .82rem;}
  .scrolled [data-testid="stHeader"] {display: none;}  /* Streamlit's own buttons would cover the last page name */
  a.next {padding: 20px;}
}
@media (prefers-reduced-motion: reduce) {.page-changed [data-testid="stTabPanel"] > div, .page-changed .st-key-bento > * {animation: none !important;} .react-aria-SelectionIndicator, a.next .arrow {transition: none !important;}}
</style><div class="bar-style"></div>"""

JS = """
export default function () {
  const tabs = () => [...document.querySelectorAll('[data-testid="stTab"]')];
  const page = () => document.querySelector('[data-testid="stMain"]');
  const scrolled = () => document.documentElement.classList.toggle("scrolled", page().scrollTop > 30);
  const changed = new MutationObserver(() => {               // a page was opened, by mouse, touch or keyboard
    document.documentElement.classList.add("page-changed");
    page().scrollTop = 0;
  });
  const onward = event => {                                  // the link at the end of a page opens the page it names
    const link = event.target.closest?.("a.next, a.go"), byKeyboard = event.detail === 0;
    // After a mouse click, let go of the name, or the next key pressed (even a screenshot shortcut) puts a ring around it.
    if (!byKeyboard && event.target.closest?.('[data-testid="stTab"]')) setTimeout(() => document.activeElement.blur());
    if (!link) return;
    event.preventDefault();
    const chat = link.matches(".go"), target = tabs()[chat ? 3 : link.hash.split("-")[1]];
    target?.click();
    if (chat) { setTimeout(() => askThere(link), 150); return; }   // a button does nothing while its page is still hidden
    if (byKeyboard) target?.focus({ preventScroll: true });
    else setTimeout(() => document.activeElement.blur());
  };
  const askThere = link => {                                 // a question in the small chat tile: press the same one on the chat page
    const same = [...document.querySelectorAll(".st-key-section-ask button")].find(button => button.textContent.trim() === link.textContent.trim());
    if (same) same.click();
    else document.querySelector(".st-key-section-ask input")?.focus();
  };
  const waiting = setInterval(() => {
    if (tabs().length < 4) return;
    clearInterval(waiting);
    page().addEventListener("scroll", scrolled, { passive: true });
    tabs().forEach(tab => changed.observe(tab, { attributes: true, attributeFilter: ["aria-selected"] }));
  }, 50);
  document.addEventListener("click", onward, true);           // true: hear it before Streamlit stops it
  return () => { clearInterval(waiting); changed.disconnect(); document.removeEventListener("click", onward, true); page()?.removeEventListener("scroll", scrolled); };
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
