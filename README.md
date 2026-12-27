# Is midnight delivery worth it?

My submission for India AI Open, Round 2, Data Analyst (Build).

1. **Nights lose money today.** A night order loses Rs 21.52, a day order earns Rs 97.17, and nights lost Rs 6.32 lakh in 8 weeks.
2. **Free delivery shows no sign of building a habit.** Its lift in night orders fell from 36.6% in week 1 to zero in week 8, with no clear rise in day orders.
3. **Gurugram and Hyderabad are too quiet.** They would get about 21 orders per store each night if everyone paid, and need 36 to 38.
4. **Recommendation:** charge everyone Rs 25, pause those two cities, keep Bengaluru, and give Mumbai a 4-week trial. That would have made about Rs 0.69 lakh.
5. **The catch:** the cost sheet leaves out refunds and counts only 22% of each discount. If refunds cost more than 58% of their value, or if Zippto pays its discounts in full, even Bengaluru stops making money.

**Live dashboard:** https://zippto-midnight-arnav.streamlit.app (if it shows a sleep screen, press the button and wait about 30 seconds)

**Read:** [report and CFO memo](https://docs.google.com/document/d/1IZf2_6v8RdqMBTtSGzV9Y94vkxJa1yQ5_ntfJvSyTKg/edit?usp=sharing) · [12 answers](docs/answer_table.md) · [data quality](docs/data_quality.md) · [unit economics](docs/unit_economics.md) · [experiment](docs/experiment.md) · [options](docs/decision.md) · [habit and forecast](docs/habit_and_forecast.md) · [forecast tests and scenarios](docs/forecast_lab.md) · [decisions](docs/decisions.md) · [AI log](docs/ai_log.md)

![The first page on a computer](docs/images/dashboard.png)

![The experiment page, where a visitor can change the test and compare it with ours](docs/images/dashboard_experiment.png)

<img src="docs/images/dashboard_phone.png" alt="The dashboard on a phone" width="320">

## Run it

Use Python 3.11. In PowerShell:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m streamlit run app\streamlit_app.py
```

If `py -3.11` says no runtime was found, run `py -0` to see the name of your Python 3.11 and use that instead, for example `py -V:Astral/CPython3.11.15`.

The dashboard needs only the small files in `app/data`. To rebuild every number, put the supplied dataset files in `data/raw`, then run these. Run `analysis\forecast_lab.py` as well for the forecast tests and scenarios.

```powershell
.venv\Scripts\python.exe analysis\run_all.py
.venv\Scripts\python.exe report\build_report.py
```

`build_report.py` writes the report and the memo as PDFs in `report/`, and needs Chrome or Edge to do it.

## Check it

| Command | What it checks |
|---|---|
| `python tests\check_setup.py` | DuckDB reads all 340,249 raw rows |
| `python tests\check_cleaning.py` | Every raw row is accounted for, copies agree, refunds find their order |
| `python tests\check_margin.py` | Cities add up to the total, and all store costs are charged |
| `python tests\reconcile.py` | 43 results match reference numbers worked out before the build |
| `python tests\check_dashboard.py` | Every page matches separate queries on the full data, changed experiments included, and the data chat declines what it can't answer |
| `python tests\check_forecast_lab.py` | The forecast tests and scenarios, worked out a second way |

## What is where

- `sql/` has the cleaning, margin and experiment queries, and one file per question in `sql/questions/`.
- `analysis/` runs the queries, the statistics and the forecast, and writes the pages in `docs/`.
- `app/` is the dashboard. `streamlit_app.py` puts the pages together, `bento.py` draws the first page, `bars.py` and `cards.py` draw Explore, `versions.py` recounts the experiment for the version a visitor picks, `ask.py` is the data chat, and `motion.py`, `navigation.py` and `opening.py` handle movement, the page bar and the opening. "Ask the data" works without an API key. With `ANTHROPIC_API_KEY` in Streamlit secrets, Claude can also write read-only queries, with row, time and usage limits.
- `report/` has the script that builds the report and the memo from the data. The finished version is the Google Doc linked above.
- `.github/` has a small job that opens the dashboard every 6 hours until 31 January 2027, so it doesn't go to sleep.
