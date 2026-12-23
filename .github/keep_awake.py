"""Open the dashboard like a visitor, and wake it if it is asleep."""
import sys
from datetime import date

from playwright.sync_api import TimeoutError, sync_playwright

URL = "https://zippto-midnight-arnav.streamlit.app/"
LAST_DAY = date(2027, 1, 31)

if date.today() > LAST_DAY:
    sys.exit("The judging period is over, so there is nothing to do.")

with sync_playwright() as p:
    page = p.chromium.launch().new_page()
    page.goto(URL, timeout=60_000)
    wake = page.get_by_role("button", name="get this app back up")
    title = page.frame_locator("iframe").first.get_by_text("Is midnight delivery worth it?")
    try:
        title.wait_for(timeout=30_000)
        print("The dashboard was awake.")
    except TimeoutError:
        wake.click(timeout=10_000)
        title.wait_for(timeout=180_000)
        print("The dashboard was asleep and is now awake.")
