# AI log

What I asked, what came back, how we checked it, and real mistakes only.

## Planning session, before the build

- **Profiling.** Claude profiled the data and calculated the reference numbers before this build began.
- **Mistake: refunds matched nothing.** Claude's first refund check joined on `order_id`, as the dataset README suggests, and matched 0 of 10,128 refund rows because refund IDs end in `-R`. Printing the match rate exposed it. Left alone, refunds would have shown as zero and net GMV since launch would have been Rs 18.8 lakh too high.

## 22 December 2026, Stage 0: setup

- **Asked:** start the build from the brief.
- **Came back:** a Python 3.11 environment, the folder layout, and quick queries testing the brief's assumptions against the raw data.
- **Checked by:** `tests/check_setup.py`, which counts the rows DuckDB reads from `orders.csv`.
- **Mistake: outdated DuckDB command.** Claude wrote the setup check with `fetchone()`, which DuckDB 2.0.1 no longer has on query results. The first run crashed, and it was changed to `fetchall()`.
- **Mistake: README command that failed here.** Claude wrote `py -3.11` without testing it. Running it showed "No suitable Python runtime found" on this computer, so the README now gives the alternative.

## 22 December 2026, Stage 1: data quality

- **Asked:** build the clean tables and show what each data problem would have cost.
- **Came back:** `sql/01_clean.sql`, `sql/01_quality_checks.sql` and `docs/data_quality.md`.
- **Checked by:** `tests/check_cleaning.py` (8 rules, all pass), a separate recount in pandas, and the reference numbers from the planning session. All three agree.
- **Mistake: half the picture on promo codes.** Claude first told me the `NIGHT15` promo was an extra night cost the brief had missed. A fuller check showed day orders have a matching promo, `SAVE15`, used on about the same share of orders (18%), so promos do not set nights apart.

## 22 December 2026, Stages 2 to 9

- **Asked:** finish the whole build without stopping after each stage.
- **Came back:** the margin tables, the 12 queries, the experiment analysis, the options, the forecast, the dashboard, the report and the memo. Claude wrote the code and drafted the text.
- **Checked by:** `tests/check_margin.py`, `tests/reconcile.py` (43 of 43 match) and `tests/check_dashboard.py`. Every page of both PDFs was also checked by eye.
- **Mistake: a chart coloured income as a loss.** The first report showed net revenue in red, the colour that means a loss everywhere else. Looking at the page images exposed it, and the chart was redrawn.
- **Mistake: the chat failed on its own examples.** Two of the four example questions were declined because the chat did not know the words "need" and "change". The tests exposed it.
- **Mistake: wording stronger than the evidence.** The first draft said free delivery "did not build a habit" and that a Mumbai trial "will settle it". The data can't prove either, so both were softened.
- **Not tested:** the optional AI mode of the chat, because no API key was set up. The version without a key is tested.


## 22 December 2026: chart ideas from another project

- **Asked:** use anything helpful from the chart guide of my accounting dashboard, without overcomplicating things.
- **Came back:** three ideas redrawn for this dashboard: a bridge showing where a night order's money goes, bars that start at the break-even point, and a shaded forecast range.
- **Checked by:** `tests/check_dashboard.py`, which now also checks that the bridge adds up to the night margin, and by looking at the pages.

## 22 December 2026: dashboard redesign

- **Asked:** make the look and layout better, developing my taste instead of copying my older project. I chose the 24-hour strip and the night-blue top when Claude offered options.
- **Came back:** an opening page with a verdict for each city, compact filters, night and day side by side on every card, stores that open when clicked, and phone layouts.
- **Checked by:** pictures of every page at computer and phone width, `tests/check_dashboard.py`, and clicking through in a browser.
- **Mistake: a test run that stopped early looked like a pass.** It showed 30 passes and no failures, but 2 checks had never run. The expected count exposed it. The script now prints how many checks finished.


## 22 December 2026: going live

- **Asked:** make the project public. I signed in to GitHub and Streamlit myself.
- **Came back:** the commits, this public repo, and the live dashboard on Python 3.11, the version it was tested on.
- **Checked by:** searching the full commit history for the raw data, private notes, keys and my email before uploading, then opening the live page signed out.

## 23 December 2026: review

- **Asked:** go through everything again, and look for gaps in the analysis and the dashboard.
- **Came back:** a test of the decision against discounts, a corrected trial rule, three new habit checks (early buyers, customer groups, day orders before and after launch), a discount switch on the dashboard, and a job that keeps the dashboard awake.
- **Checked by:** `tests/reconcile.py` (43 of 43 still match), `tests/check_dashboard.py`, and pictures of every page at computer, tablet and phone width.
- **Mistake: a key risk was left out of the decision.** Claude had worked out on 22 December that paying discounts in full makes nights worse, but never tested the recommendation against it. Doing so shows Bengaluru only about breaks even. The report and memo now say so.
- **Mistake: a stop rule that would close a city covering its costs.** Claude rounded Mumbai's break-even of 37.1 up to 38. Working out the chance of passing exposed it.
- **Mistake: wrong advice about the live app.** Claude said one visit a day would keep it awake. Streamlit's limit is 12 hours, and the app was asleep when checked.
- **Mistake: one city's number used for two.** The text said Gurugram and Hyderabad both need about 38 orders. Hyderabad needs 36.
- **Mistake: an update broke the live page for a few minutes.** The app kept the old results in memory while running the new code, so the first page showed an error. Opening the live link after the update exposed it. The app now reloads its data whenever a data file changes.

## 24 December 2026: dashboard rebuild

- **Asked:** rebuild how the dashboard looks and works, one part at a time, on my instructions. I asked for a smooth opening, city tiles that explain themselves, a readable 24-hour chart, the reasons behind the refund and discount choices, page names that stay on screen, and more white space. I picked the bento layout from pictures of several styles.
- **Came back:** those parts, and the first page laid out as a bento grid. No number, query or analysis changed.
- **Checked by:** `tests/check_dashboard.py`, which grew from 33 to 44 checks, filming each movement frame by frame in a browser, and pictures of the pages at phone, tablet and computer widths.
- **Mistake: a box that jumped on every click.** I noticed that changing the refund choice felt jerky. Filming it showed the title disappearing for a moment, so the box shrank by 36 pixels and sprang back. Everything is now drawn once, in order.
- **Mistake: a title that vanished.** While fixing that jump, Claude's fade hid the title completely. The measurements looked fine and a picture exposed it.
- **Mistake: an opening that froze.** The midnight screen stopped halfway when the browser was busy loading charts. Filming it on a busy computer exposed it, and it was rebuilt with a kind of movement that keeps running.
- **Mistake: a chat tile that didn't ask.** Its questions opened the chat page without asking anything. Testing with real clicks exposed it.

## 24 and 25 December 2026: Explore, the chat, the experiment page and the forecast

- **Asked:** make the dashboard cover the whole brief, make filters move smoothly, fix the chat, let visitors change the experiment and compare it with ours, and see if the forecast can be better. I chose the calmer experiment page after calling the first picture cluttered.
- **Came back:** a drill-down from all cities to one store's nights, number cards that open to show what is behind them, a chat that knows about 50 more questions, an experiment page with four choices, and eight forecast methods tested against each other.
- **Checked by:** `tests/check_dashboard.py`, which grew from 44 to 147 checks, `tests/check_forecast_lab.py` (33 checks), filming every filter change frame by frame, and clicking through the live site signed out at computer and phone width.
- **Mistake: a forecast range that was too narrow.** The first 95% range, 3,427 to 3,649 orders a week, came from only 10 tests. Testing it on made-up histories showed it would hold the answer about 76% of the time. It is now 3,330 to 3,680 in the report and on the dashboard. The forecast itself did not change, and none of the other methods beat it by more than luck explains.
- **Mistake: a chat that answered a different question.** "How many customers order at night?" was answered with orders, because the word "customers" was ignored. Trying about 200 questions exposed more like it. The ones we found now get the right answer or are declined.
- **Mistake: small lines that made tiny changes look big.** Weekly margin moved only from Rs 76.66 to 77.85, but Claude's line looked like a real rise. The lines were replaced by bars that start at zero.
- **Mistake: charts that were redrawn on every filter change.** I found the page stressful to use. Filming showed the old and new charts on screen together for a moment. The charts now stay in place and slide.
- **Mistake: two cities open at once.** I noticed text running over other text on the first page. It happened with every pair of cities, so only one can be open now.
- **Not tested:** a real phone. Phone layouts were checked in a browser at phone width.

## 27 December 2026: before submitting

- **Asked:** go through everything, find the errors and fix them.
- **Came back:** the report and the memo in one Google Doc, links from the dashboard to the report and the code, new screenshots, and this log brought up to date. The report's page about AI now also says what I decided. No published number changed.
- **Checked by:** every script in `tests/`, reading the report and memo from start to finish, and using the live site signed out.
