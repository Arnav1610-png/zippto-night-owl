"""The opening: the question fills a midnight screen, then shrinks into the top right as the dashboard slides up.

It plays once per page load, never when a filter changes. A click, a key or a scroll hurries it along.
If a browser can't run it, or the visitor has asked for less motion, the dashboard simply appears.
"""
import streamlit as st

# The keep-awake job in .github/ looks for this exact text, and must find it only once. So the large copy
# is drawn by the CSS instead of being written into the page a second time.
QUESTION = "Is midnight delivery worth it?"

# On a slow connection Streamlit shows headings first, this styling next, and the opening's code last.
# So the dashboard starts folded to 1 pixel, and this styling unfolds it behind a plain midnight screen.
# If the code never comes, that screen fades away by itself after 7 seconds.
NIGHTFALL = """
<style>
.nightfall {position: fixed; inset: 0; z-index: 999999; background: #0C1730;
            animation: night-in .45s ease-out both, night-out .4s linear 7s forwards;}
@keyframes night-in {from {opacity: 0;}} @keyframes night-out {to {opacity: 0; visibility: hidden;}}
.zippto-opened .nightfall {display: none;}
@media (prefers-reduced-motion: reduce) {.nightfall {display: none;}}
[data-testid="stElementContainer"]:has(.nightfall) {position: absolute;}
.st-key-dashboard {height: auto !important; max-height: none !important; overflow: visible !important; animation: unfold .45s step-end both;}
@keyframes unfold {from {visibility: hidden;}}
</style><div class="nightfall"></div>"""

HTML = f"""
<div class="opening">
  <button class="ask" type="button" title="Play the opening again">{"".join(f"<b>{word}</b> " for word in QUESTION.split())}</button>
  <div class="cover" hidden>
    <button class="skip" type="button">Skip</button>
    <div class="stage" aria-hidden="true"><div class="big">{"".join(f'<b data-word="{word}"></b> ' for word in QUESTION.split())}</div></div>
  </div>
</div>"""

CSS = """
.opening {position: relative; height: 0; font-family: inherit;}
.opening b {display: inline-block; font-weight: 600;}
.opening .ask, .opening .big {letter-spacing: -.035em; line-height: 1.12; white-space: nowrap; color: #FFFFFF;}
.opening button {background: none; border: 0; padding: 0; font: inherit; color: #FFFFFF; cursor: pointer;}
.opening button:focus-visible {outline: 2px solid #FFFFFF; outline-offset: 6px; border-radius: 2px;}
/* The question rests in the bar at the top. --edge lines it up with the page and keeps it clear of Streamlit's own buttons. */
.opening .ask {position: fixed; z-index: 6; top: 20px; right: var(--edge, 0px); font-size: 1.1rem;}
.opening .ask:hover b {text-decoration: underline; text-underline-offset: 4px;}
.opening .cover {position: fixed; inset: 0; z-index: 1000000; cursor: pointer;}
.opening .cover::before {content: ""; position: absolute; inset: 0; background: #0C1730;}
.opening .stage {position: absolute; inset: 0 0 230px; display: grid; place-content: center;}
/* At this size the question is as wide as the 24 hours below it: it is 13.07 em long. */
.opening .big {font-size: min(5.35rem, calc((100vw - 175px) / 13.07)); text-align: center; transform-origin: 0 0; will-change: transform;}
.opening .big b::before {content: attr(data-word);}
.opening .big b {opacity: 0;}
.opening .skip {position: absolute; z-index: 1; left: 5vw; top: 1.15rem; font-size: .875rem; color: #AEBBD0;}
@media (max-width: 1080px) {.opening .big {font-size: calc((100vw - 95px) / 13.07);}}
@media (max-width: 640px) {
  .opening .big {font-size: 15vw; white-space: normal; max-width: 92vw;}
  .opening .ask {position: absolute; font-size: .95rem;}
}
"""

JS = """
const GLIDE = "cubic-bezier(.62, 0, .14, 1)";  // starts gently and settles slowly, like a window going to the dock
const POP = "cubic-bezier(.2, .9, .25, 1)";

export default function ({ parentElement }) {
  const root = parentElement.querySelector(".opening");
  const ask = root.querySelector(".ask");
  keepClearOfToolbar(root, ask);
  ask.onclick = () => play(root, true);
  if (!window.zipptoOpened) {            // Streamlit runs this again on every click, but it should open once
    window.zipptoOpened = true;
    if (!matchMedia("(prefers-reduced-motion: reduce)").matches) play(root);
    setTimeout(() => document.documentElement.classList.add("zippto-opened"), 500);  // the opening has taken over
  }
}

function keepClearOfToolbar(root, ask) {
  const measure = () => {
    const phone = innerWidth <= 640, edge = phone ? 0 : innerWidth - root.getBoundingClientRect().right;
    root.style.setProperty("--edge", edge + "px");
    const buttons = [...document.querySelectorAll('[data-testid="stHeader"] button, [data-testid="stHeader"] a')]
      .map(b => b.getBoundingClientRect()).filter(b => b.width);
    const overlap = ask.getBoundingClientRect().right + 16 - Math.min(...buttons.map(b => b.left));
    if (buttons.length && overlap > 0) root.style.setProperty("--edge", edge + overlap + "px");
  };
  root.watcher?.disconnect();
  root.watcher = new ResizeObserver(measure);   // the page gets its final width a moment after it appears
  root.watcher.observe(root);
  [1500, 5000].forEach(ms => setTimeout(measure, ms));   // the live site adds its buttons later still
  window.onresize = measure;
}

// reopen: the small question was clicked, so it grows back out of the corner instead of popping up.
async function play(root, reopen = false) {
  const cover = root.querySelector(".cover"), ask = root.querySelector(".ask");
  if (!cover.hidden) return;
  const moves = [], waits = [];
  let speed = 1;
  const move = (element, frames, options) => {
    const m = element.animate(frames, { fill: "both", ...options });
    m.playbackRate = speed;
    moves.push(m);
  };
  const wait = ms => new Promise(done => { waits.push(done); setTimeout(done, ms / speed); });
  const hurry = () => { speed = 4; moves.forEach(m => m.updatePlaybackRate(4)); waits.forEach(done => done()); };
  const events = ["pointerdown", "keydown", "wheel"];
  events.forEach(e => addEventListener(e, hurry, { passive: true }));
  try {
    await perform(cover, ask, reopen, move, wait);
  } finally {                            // whatever happens, never leave the cover over the dashboard
    ask.style.visibility = "";
    cover.hidden = true;
    events.forEach(e => removeEventListener(e, hurry));
    await Promise.allSettled(moves.map(m => m.finished));
    moves.forEach(m => m.cancel());
  }
}

async function perform(cover, ask, reopen, move, wait) {
  const big = cover.querySelector(".big"), size = element => parseFloat(getComputedStyle(element).fontSize);
  // The move that puts the large question exactly over the small one, right edge to right edge.
  const toCorner = () => {
    const from = big.getBoundingClientRect(), to = ask.getBoundingClientRect(), scale = size(ask) / size(big);
    return { transform: `translate(${to.right - from.width * scale - from.left}px, ${to.top - from.top}px) scale(${scale})` };
  };

  // 1. Night falls, and the question pops up word by word.
  const page = document.querySelector('[data-testid="stMain"]'), first = document.querySelector('[data-testid="stTab"]');
  if (first && first.ariaSelected !== "true") first.click();  // it belongs to the first page
  if (page) page.scrollTop = 0;
  cover.hidden = false;
  ask.style.visibility = "hidden";
  move(cover, [{ opacity: 0 }, { opacity: 1 }], { duration: 450, easing: "ease-out" });
  await Promise.race([document.fonts.load("600 90px Inter"), wait(900)]);
  if (reopen) move(big, [toCorner(), { transform: "none" }], { duration: 1100, easing: GLIDE });
  big.querySelectorAll("b").forEach((word, i) => move(word,
    [{ opacity: 0, transform: "translateY(.45em) scale(.94)" }, { opacity: 1, transform: "none" }],
    reopen ? { duration: 1 } : { duration: 900, delay: 250 + 110 * i, easing: POP }));

  // 2. When the data is ready, the 24 hours of the day rise one by one along the bottom.
  const hero = await until(() => document.querySelector(".hero"), 12000);
  if (!hero) return;
  const below = [...hero.closest('[data-testid="stTabPanel"] > div').children].slice(1);  // everything under the blue area
  const sheet = [hero.querySelector(".band"), hero.querySelector(".strip"), ...below];
  const words = [document.querySelector('[role="tablist"]'), ...hero.querySelectorAll(".title, p, .note")];
  const away = { transform: `translateY(${Math.max(0, innerHeight - hero.getBoundingClientRect().bottom)}px)` };
  sheet.forEach(part => move(part, [away, away], { duration: 1 }));
  words.forEach(part => move(part, [{ opacity: 0 }, { opacity: 0 }], { duration: 1 }));
  hero.querySelectorAll(".bar").forEach((bar, i) => move(bar,
    [{ transform: "scaleY(0)" }, { transform: "none" }], { duration: 800, delay: 650 + 32 * i, easing: POP }));
  move(cover, [{ opacity: 1 }, { opacity: 0 }], { duration: 500, delay: 650, pseudoElement: "::before" });
  await wait(2350);

  // 3. The question shrinks into the top right while the dashboard slides up, all on one curve.
  const slide = { duration: 1400, easing: GLIDE };
  sheet.forEach(part => move(part, [away, { transform: "none" }], slide));
  move(big, [{ transform: "none" }, toCorner()], slide);  // measured now, because the page was still loading before
  words.forEach((part, i) => move(part, [{ opacity: 0, transform: "translateY(14px)" }, { opacity: 1, transform: "none" }],
    { duration: 700, delay: 950 + 110 * i, easing: POP }));
  // On a phone the large question takes three lines, so it fades out on the way and the one-line version fades in.
  const wrapped = big.offsetHeight > 1.5 * size(big);
  if (wrapped) move(big, [{ opacity: 1 }, { opacity: 0 }], { duration: 300, delay: 750 });
  await wait(wrapped ? 1000 : 1400);
  ask.style.visibility = "";
  if (wrapped) move(ask, [{ opacity: 0 }, { opacity: 1 }], { duration: 400 });
}

async function until(found, limit) {
  const end = Date.now() + limit;
  while (Date.now() < end) {
    const thing = found();
    if (thing) return thing;
    await new Promise(next => setTimeout(next, 50));
  }
  return null;
}
"""

_opening = st.components.v2.component("zippto_opening", html=HTML, css=CSS, js=JS, isolate_styles=False)


def show():
    """Call this before anything slow, so the question is on screen while the data loads.

    Returns the container that the dashboard goes in.
    """
    st.markdown(NIGHTFALL, unsafe_allow_html=True)
    _opening(key="opening")
    return st.container(height=1, border=False, key="dashboard")
