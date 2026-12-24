"""The motion every page shares. When something changes, numbers count, titles fade and lines bend to their new shape.

Bars slide by themselves, because the browser moves them (see --slide in bars.py and bento.py). This script keeps the rest in step.
"""
import streamlit as st

JS = """
const LENGTH = 900, EASING = "cubic-bezier(.45, .05, .15, 1)";   // the same as --slide in the page's styles
const UNITS = { crore: 1e7, lakh: 1e5 };
const read = text => parseFloat(text.replace("\u2212", "-").replace(/[^0-9.-]/g, "")) * (UNITS[text.match(/crore|lakh/)?.[0]] ?? 1);
const spots = points => points.trim().split(" ").map(spot => spot.split(",").map(Number));
const write = (value, like, plus) => {                         // a number on its way, written like the one it is going to
  const unit = !/crore|lakh/.test(like) ? "" : Math.abs(value) >= UNITS.crore ? "crore" : "lakh";
  const digits = like.match(/[.]([0-9]+)/)?.[1].length ?? 0;
  const size = (Math.abs(value) / (UNITS[unit] ?? 1)).toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits });
  return (!/[1-9]/.test(size) ? "" : value < 0 ? "\u2212" : plus ? "+" : "") + (like.includes("\u20b9") ? "\u20b9" : "") + size + (unit && " " + unit) + (like.includes("%") ? "%" : "");
};
export default function () {
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const moving = new WeakMap();                                // what each number, text or line shows right now

  const glide = (known, draw) => {                             // draw(0 to 1) for every frame, in step with the bars
    const clock = known.clock = new Animation(new KeyframeEffect(null, null, { duration: LENGTH, easing: EASING, fill: "both" }));
    const step = () => {
      if (known.clock !== clock) return;                       // a newer change took over
      const part = clock.effect.getComputedTiming().progress ?? 1;
      draw(part);
      watcher.takeRecords();                                   // our own writing is not a change
      if (part < 1) requestAnimationFrame(step);
    };
    clock.play();
    step();                                                    // before the browser draws, so the new value never flashes
  };

  const count = (number, known) => {
    const text = number.textContent, from = known.value ?? read(known.old), to = read(text), node = number.firstChild;
    known.clock = null;
    known.value = to;
    known.plus ||= text[0] === "+" || known.old[0] === "+";    // this one is written with a plus when it is above zero
    if (isNaN(from) || isNaN(to) || from === to) return;
    glide(known, part => {
      known.value = from + (to - from) * part;
      node.nodeValue = part < 1 ? write(known.value, text, known.plus) : text;
    });
  };

  const fade = (words, known) => {                             // the old words fade out, then the new ones fade in
    known.next = words.textContent;
    known.shown ??= known.old;
    words.firstChild.nodeValue = known.shown;
    if (known.fading) return;
    known.fading = true;
    const out = words.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 200, easing: "ease-in", fill: "forwards" });
    out.onfinish = () => {
      known.fading = false;
      words.firstChild.nodeValue = known.shown = known.next;
      watcher.takeRecords();
      words.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 500, easing: "ease-out" });
      out.cancel();
    };
  };

  const bend = (line, known) => {
    const goal = line.getAttribute("points"), to = spots(goal), from = known.spots ?? spots(known.old);
    glide(known, part => {
      known.spots = to.map(([x, y], i) => [x, from[i][1] + (y - from[i][1]) * part]);
      line.setAttribute("points", part < 1 ? known.spots.map(([x, y]) => x + "," + y.toFixed(2)).join(" ") : goal);
    });
  };

  const watcher = new MutationObserver(records => {
    if (calm) return;
    const changed = new Map();                                 // each part once, with what it said first
    for (const { target, oldValue } of records) {
      const part = target.nodeType === 3 ? target.parentElement : target;
      if (part?.matches(".count, .fades, polyline.bends") && !changed.has(part)) changed.set(part, oldValue);
    }
    changed.forEach((old, part) => {
      const known = moving.get(part) ?? {};
      moving.set(part, Object.assign(known, { old }));
      (part.matches(".count") ? count : part.matches(".fades") ? fade : bend)(part, known);
    });
    watcher.takeRecords();
  });
  const waiting = setInterval(() => {
    const pages = document.querySelector('[data-testid="stTabs"]');
    if (!pages) return;
    clearInterval(waiting);
    watcher.observe(pages, { subtree: true, characterData: true, characterDataOldValue: true, attributes: true, attributeOldValue: true, attributeFilter: ["points"] });
  }, 100);
  return () => { clearInterval(waiting); watcher.disconnect(); };
}
"""
_motion = st.components.v2.component("zippto_motion", js=JS, isolate_styles=False)


def start():
    """Call it once. It looks after everything with the class "count" or "fades", and lines with the class "bends"."""
    _motion(key="motion")
