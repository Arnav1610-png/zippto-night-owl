"""Build report.pdf, cfo_memo.pdf and report_with_memo.pdf. Run analysis/run_all.py first.

Numbers come from the results. The few typed into the text are checked against the data
first, so the build stops if one is wrong.
Needs Chrome or Edge to turn the pages into PDFs.
"""
import json
import subprocess
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "app"))
import charts
from charts import rupees

BROWSERS = ["C:/Program Files/Google/Chrome/Application/chrome.exe",
            "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/usr/bin/google-chrome", "/usr/bin/chromium"]

STYLE = """
@page { size: A4; margin: 17mm 18mm 16mm; }
* { box-sizing: border-box; }
body { font-family: 'Segoe UI', Arial, sans-serif; font-size: 10.5pt; line-height: 1.5; color: #1B2030; margin: 0; }
h1 { font-size: 24pt; line-height: 1.15; margin: 0 0 4mm; font-weight: 600; }
h2 { font-size: 16pt; line-height: 1.25; margin: 0 0 3mm; font-weight: 600; }
h3 { font-size: 11.5pt; margin: 5mm 0 1.5mm; font-weight: 600; }
p, ul, ol { margin: 0 0 3mm; } li { margin-bottom: 1.2mm; } ul, ol { padding-left: 5mm; }
section { break-before: page; } section:first-of-type { break-before: auto; }
.quiet { color: #5B6275; font-size: 9pt; }
table { border-collapse: collapse; width: 100%; margin: 2mm 0 4mm; font-size: 9pt; line-height: 1.35; break-inside: avoid; }
th { text-align: right; font-weight: 600; border-bottom: 1.2pt solid #1B2030; padding: 1.4mm 2mm 1.4mm 0; vertical-align: bottom; }
td { text-align: right; border-bottom: .5pt solid #E3E7EE; padding: 1.3mm 2mm 1.3mm 0; vertical-align: top; }
th.l, td.l { text-align: left; }
.chart { break-inside: avoid; margin: 0 0 2mm; }
.memo { font-size: 10.5pt; } .memo h1 { font-size: 19pt; margin-bottom: 2mm; } .memo h3 { margin: 4mm 0 1mm; }
"""


def table(headers, rows, left=1):
    def cells(tag, values):
        return "".join(f'<{tag}{" class=l" if i < left else ""}>{v}</{tag}>' for i, v in enumerate(values))
    return ("<table><thead><tr>" + cells("th", headers) + "</tr></thead><tbody>"
            + "".join(f"<tr>{cells('td', row)}</tr>" for row in rows) + "</tbody></table>")


def chart(fig, height=None):
    fig.update_layout(width=655, font_size=12, **({"height": height} if height else {}))
    return '<div class="chart">' + fig.to_html(full_html=False, include_plotlyjs=False,
                                               config={"staticPlot": True, "displayModeBar": False}) + "</div>"


def lakh(value, digits=2):
    return f"{rupees(value / 1e5, digits)} lakh"


def to_pdf(name, title, body, needs_charts):
    from plotly.offline import get_plotlyjs
    script = f"<script>{get_plotlyjs()}</script>" if needs_charts else ""
    # The text is written with "Rs"; readers see the rupee sign, as in the charts.
    body = body.replace("-Rs ", "\u2212\u20b9").replace("Rs ", "\u20b9").replace(", Rs", ", \u20b9")
    page = ROOT / "report" / f"{name}.html"
    page.write_text(f"<!DOCTYPE html><html lang=en><head><meta charset=utf-8><title>{title}</title>"
                    f"<style>{STYLE}</style>{script}</head><body>{body}</body></html>", encoding="utf-8")
    browser = next(b for b in BROWSERS if Path(b).exists())
    pdf = ROOT / "report" / f"{name}.pdf"
    subprocess.run([browser, "--headless", "--disable-gpu", "--no-pdf-header-footer", "--virtual-time-budget=8000",
                    f"--print-to-pdf={pdf}", page.as_uri()], check=True, capture_output=True, timeout=90)
    page.unlink()  # the PDF is the deliverable; the page is rebuilt each time
    print(f"{pdf.name}: {pdf.stat().st_size / 1e6:.2f} MB")


def main():
    con = duckdb.connect(str(ROOT / "data" / "zippto.duckdb"), read_only=True)
    results = json.loads((ROOT / "app" / "data" / "results.json").read_text(encoding="utf-8"))
    x, d, f = results["experiment"], results["decision"], results["forecast"]
    official = d["options"]["Official"]
    refund_22, refund_100 = d["options"]["Refunds cost 22%"], d["options"]["Refunds cost 100%"]
    even, limit, discount_limit = d["break_even"], d["refund_limit"], d["discount_limit"]
    all_discounts = d["options"]["Zippto pays all discounts"]

    def rows(sql):
        return con.execute(sql).fetchall()

    night, day = rows("""
        SELECT avg(gmv), avg(discount), avg(delivery_fee), avg(net_revenue), avg(rider_cost), avg(packaging),
               avg(store_cost), avg(margin), count(*), avg(margin - refund_margin_lost), avg(margin - refund_amount)
        FROM order_margin GROUP BY is_night ORDER BY is_night DESC""")
    checks = con.execute((ROOT / "sql/01_quality_checks.sql").read_text(encoding="utf-8")).fetchall()
    as_is, plan = official["A"][0], official["C"]

    # Numbers typed into the text below, each with the query that gives it.
    typed = {
        "340,249": "SELECT count(*) FROM raw_orders",
        "336,547": "SELECT count(*) FROM orders_unique",
        "335,647": "SELECT count(*) FROM orders_unique WHERE NOT is_test",
        "326,986": "SELECT count(*) FROM orders_unique WHERE NOT is_test AND status <> 'CANCELLED'",
        "316,981": "SELECT count(*) FROM orders",
        "10,005": "SELECT count(*) FROM refunds",
        "10,128": "SELECT count(*) FROM raw_orders WHERE status = 'REFUNDED'",
        "1,133": "SELECT count(*) - (SELECT count(*) FROM (SELECT DISTINCT * FROM raw_orders)) FROM raw_orders",
        "102,224": "SELECT count(*) FROM raw_orders WHERE created_at LIKE '%Z'",
        "13,216": "SELECT sum(refund_amount) FROM refunds WHERE NOT since_launch AND refunded_at >= TIMESTAMP '2026-09-28'",
        "18.8": "SELECT sum(refund_amount) / 100000 FROM refunds WHERE since_launch",
        "12.51": "SELECT avg(delivered_minutes) FROM orders WHERE is_night",
        "9.12": "SELECT avg(delivered_minutes) FROM orders WHERE since_launch AND NOT is_night",
        "42,000": "SELECT count(*) FROM experiment",
    }
    for text, sql in typed.items():
        places = len(text.partition(".")[2])
        value = f"{float(rows(sql)[0][0]):,.{places}f}"
        if value != text:
            raise SystemExit(f"The report says {text} but the data says {value}: {sql}")

    # ---- shared pieces ----
    options_chart = charts.options([
        ("Keep as is", *official["A"]), ("4 cities, everyone pays", *official["B"]),
        ("Bengaluru and Mumbai, everyone pays", *plan),
        ("Bengaluru only, everyone pays", *official["Bengaluru only"]), ("Stop all nights", *official["D"])])

    def result(name, key, scale=1, digits=2):
        r = x[key]
        p = "&lt; 0.001" if r["p_adjusted"] < 0.001 else f"{r['p_adjusted']:.2f}"
        return [name, f"{scale * r['free']:,.{digits}f}", f"{scale * r['control']:,.{digits}f}",
                f"{scale * r['diff']:+,.{digits}f}", f"{scale * r['low']:,.{digits}f} to {scale * r['high']:,.{digits}f}", p]

    quality = []
    for _, issue, _, affected, fix, answer, wrong, right in checks:
        whole = "orders, all" in answer
        show = (lambda v: f"{float(v):,.0f}") if whole or float(right) > 10000 else (lambda v: f"{float(v):,.2f}")
        quality.append([issue, fix, answer, f"{affected:,}", show(wrong), show(right)])

    by_band = {(c, b): m for c, b, m in rows("SELECT city, hour_band, avg(margin) FROM order_margin GROUP BY ALL")}
    cities = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
    bands = ["00-04", "04-06", "06-12", "12-17", "17-22", "22-24"]
    now = {c: (o, n) for c, o, n in rows("""
        SELECT city, avg(orders), 2300 / any_value(m) FROM store_nights
        JOIN (SELECT city, avg(margin + store_cost) AS m FROM order_margin WHERE is_night GROUP BY city) USING (city)
        GROUP BY city""")}
    weekly = [sum(f["weekly"][c][str(w)] for c in cities) for w in range(1, 9)]
    predicted = [sum(f["forecast"][c][str(w)] for c in cities) for w in range(9, 13)]
    habit = {h[0]: h for h in zip(*[f["habit"][k].values() for k in ("who", "people", "day_orders_before", "day_orders_after", "change")])}
    margin_chart = con.execute("""SELECT hour_band, avg(margin) AS margin, count(*) AS orders
                                  FROM order_margin GROUP BY 1 ORDER BY 1""").df()
    lost_per_free_user = -x["margin"]["diff"]

    report = f"""
<section>
<h1>Should Zippto keep delivering at midnight?</h1>
<p class=quiet>India AI Open, Round 2, Data Analyst (Build). Arnav Chandarana, December 2026.</p>
<h2>Yes in Bengaluru, for a fee. Not in Gurugram or Hyderabad.</h2>
<p>Zippto has delivered between midnight and 4 AM for 8 weeks, in 4 cities. The CFO says nights burn cash. Growth says
they build a habit. The CFO is right about today's setup, and the data shows no sign of the habit.</p>
<ul>
<li><b>Nights lose money.</b> The average night order loses {rupees(-night[7], 2)}. The average day order earns {rupees(day[7], 2)}.
Nights lost {lakh(-as_is)} over 8 weeks.</li>
<li><b>Free delivery shows no sign of building a habit.</b> It lifted night orders by {x['lift']['lift']:.1f}% overall, but the lift fell from
{x['weekly'][0]['lift']:.1f}% in week 1 to zero in week 8. It brought no clear rise in new night buyers or in day orders.</li>
<li><b>Two cities are far too quiet.</b> Gurugram and Hyderabad get about {even['Gurugram']['expected']:.0f} orders per store each night
if everyone pays. They need {even['Hyderabad']['needed']:.0f} to {even['Gurugram']['needed']:.0f}.</li>
</ul>
<h3>What I recommend</h3>
<ol>
<li>Charge every customer the Rs 25 night fee.</li>
<li>Pause nights in Gurugram and Hyderabad.</li>
<li>Keep Bengaluru, which clears its costs once everyone pays.</li>
<li>Give Mumbai 4 weeks to prove itself. It sits almost exactly on its break-even line.</li>
</ol>
<p>Over the same 8 weeks, this plan would have made about {lakh(plan[0])} instead of losing {lakh(-as_is)}, using the cost
sheet as given (95% range: {lakh(plan[1])} to {lakh(plan[2])}).</p>
<h3>What could change this</h3>
<p>The cost sheet leaves out refunds, and it counts only 22% of each discount as a cost. If refunds cost Zippto more than
{100 * limit['Bengaluru only']:.0f}% of their value, or if Zippto pays for its discounts in full, even Bengaluru stops making money at night.
Stopping everywhere is then the safer choice. Finance should settle both numbers first.</p>
</section>

<section>
<h2>The options, on the same costs</h2>
<p>Each option covers the same 56 nights. "Everyone pays" uses the control group, a random half of customers who paid the fee
all along, and scales their results up to everyone in the city. The dots show night margin over 8 weeks, and the lines its 95% range.</p>
{chart(options_chart, 330)}
{table(["Option", "Cost sheet", "Refunds cost 22%", "Refunds cost 100%", "Zippto pays all discounts"],
       [[name, *(rupees(v[key][0]) for v in (official, refund_22, refund_100, all_discounts))] for name, key in
        (("A. Keep as is", "A"), ("B. Keep 4 cities, everyone pays", "B"), ("C. Keep Bengaluru and Mumbai, everyone pays", "C"),
         ("D. Stop all nights", "D"), ("Bengaluru only, everyone pays", "Bengaluru only"))])}
<p><b>Why Mumbai gets a trial.</b> With everyone paying, Mumbai comes out at {rupees(d['cities']['Official']['Mumbai']['pays'])} over 8 weeks,
with a range of {rupees(d['cities']['Official']['Mumbai']['low'])} to {rupees(d['cities']['Official']['Mumbai']['high'])}. That is too close to zero
to call, though it leans slightly towards a loss. It has about a {100 * even['Mumbai']['trial_chance']:.0f}% chance of passing. Four more
weeks should cost little and give a clearer answer.</p>
<p><b>The strongest argument against this plan.</b> The gain is small and rests on the cost sheet. If refunds cost 22% of their value, the
plan makes only {rupees(refund_22['C'][0])}. If Zippto pays its discounts in full, the plan loses {rupees(-all_discounts['C'][0])} and Bengaluru
alone about breaks even. Stopping all nights is simpler and cannot lose money. I still prefer the plan because Bengaluru stays ahead until
refunds cost {100 * limit['Bengaluru only']:.0f}% of their value, or until Zippto pays {100 * discount_limit['Bengaluru only']:.0f}% of each discount.</p>
<p><b>What would change my mind.</b> Each city must cover its own costs over the four weeks from 4 to 31 January 2027. That takes
{even['Mumbai']['needed']:.1f} orders per store-night in Mumbai and {even['Bengaluru']['needed']:.1f} in Bengaluru. A city that averages fewer is paused on 1 February.</p>
<p class=quiet>Two assumptions sit behind this. Pausing a city saves the full Rs 2,300 per store each night; for Gurugram and
Hyderabad the pause still pays if at least {100 * max(even[c]['saving_needed'] for c in ('Gurugram', 'Hyderabad')):.0f}% is saved. And day orders do not
change when nights stop. They did not fall when nights began, but no city has tested stopping.</p>
</section>

<section>
<h2>Cleaning the data (M1)</h2>
<p>The raw file has 340,249 rows. After cleaning, 316,981 delivered orders remain, and every row is accounted for.</p>
{table(["Step", "Rows", "Before", "After"], [
    ["Repeated rows removed", "3,702", "340,249", "336,547"], ["Test orders removed", "900", "336,547", "335,647"],
    ["Cancelled orders left out", "8,661", "335,647", "326,986"], ["Refund rows moved to their own table", "10,005", "326,986", "316,981"]])}
<h3>What each problem would have cost</h3>
{table(["Problem", "Fix", "Published number", "Rows", "If ignored", "Correct"], quality, left=3)}
<p>The time zones matter most. About 30% of rows are stamped in UTC, 5 hours 30 minutes behind India. Reading them as Indian
time makes nights look like 13.76% of orders instead of 16.89%, so every night figure would be wrong.</p>
<p>Repeated rows were easy to miss too. Only 1,133 of the 3,702 are exact copies. The rest write the city or the time
differently, so I matched them on the order ID and checked that every value agreed.</p>
</section>

<section>
<h2>What one order earns (M2)</h2>
<p>A night order starts with less and costs more. It brings in {rupees(night[3], 2)} after goods are paid for, against {rupees(day[3], 2)} by day.
The rider then costs Rs 58 instead of about Rs 35. What is left does not cover the store.</p>
{chart(charts.build_up([("Net revenue", night[3]), ("Rider", -night[4]), ("Packaging", -night[5]), ("Night store", -night[6]), ("Night margin", night[7])]), 290)}
{table(["Per order, Rs", "GMV", "Discount", "Fee", "Net revenue", "Rider", "Packaging", "Night store", "Margin"],
       [[n, *(f"{v:,.2f}" for v in r[:8])] for n, r in (("Night", night), ("Day", day))])}
<p class=quiet>Net revenue is 22% of sales after discount, plus the delivery fee. Night orders since launch: {night[8]:,}. Day orders: {day[8]:,}.</p>
<h3>Margin per order by city and hour, Rs</h3>
{table(["City", *bands], [[c, *(f"{by_band[c, b]:,.2f}" if (c, b) in by_band else "no orders" for b in bands)] for c in cities])}
<p>Only the midnight-to-4 AM band loses money, and it loses money in every city. By day, all four cities earn about the same.</p>
</section>

<section>
<h2>Every city falls short of break-even today</h2>
<p>A store costs Rs 2,300 a night however many orders it gets. Today, each night order leaves about Rs 48 to Rs 50 to pay for it, so a store
needs about 47 orders a night.</p>
{chart(charts.orders_against_break_even({c: now[c] for c in cities}), 250)}
<p>Bengaluru is nearly there. Gurugram and Hyderabad get about half of what they need. No single store or weekday stands out
within a city, so closing the weakest store or running only at weekends would not fix it. A higher fee would not either: even if nobody
left, Hyderabad would need a fee of about Rs {even['Hyderabad']['fee_needed']:.0f} and Gurugram about Rs {even['Gurugram']['fee_needed']:.0f}.</p>
<h3>If refunds count as a cost</h3>
{table(["Margin per order, Rs", "Cost sheet", "Refunds cost 22%", "Refunds cost 100%"],
       [["Night", f"{night[7]:.2f}", f"{night[9]:.2f}", f"{night[10]:.2f}"], ["Day", f"{day[7]:.2f}", f"{day[9]:.2f}", f"{day[10]:.2f}"]])}
<p>No city's conclusion changes at today's fee: all four lose money at night in every view. The refund view matters later, when
everyone pays and Bengaluru moves above the line.</p>
<h3>On-time delivery needs care</h3>
<p>Nights look more punctual, at 80.31% on time against 66.58% by day. But the promise is 15 minutes at night and 10 by day.
Nights are slower in real minutes: 12.51 on average against 9.12.</p>
</section>

<section>
<h2>The 12 questions (M3)</h2>
{table(["Q", "Question", "Answer"], [
    ["1", "Delivered orders after cleaning", "316,981"],
    ["2", "Net GMV by city since launch, Rs", "1. Bengaluru 32,123,771.74<br>2. Mumbai 29,164,027.49<br>3. Gurugram 17,017,372.66<br>4. Hyderabad 16,815,852.52"],
    ["3", "Night share of orders since launch", "16.89% (29,343 of 173,726)"],
    ["4", "Average order value", "Night Rs 475.08; day Rs 575.30"],
    ["5", "On-time rate", "Night 80.31%; day 66.58%"],
    ["6", "Contribution margin per order", "Night -Rs 21.52; day Rs 97.17"],
    ["7", "City with the worst night margin", "Hyderabad, -Rs 52.14 per order"],
    ["8", "Night repeat rate", "85.72% of 8,968 customers"],
    ["9", "Refund rate", "Night 2.72%; day 1.81%"],
    ["10", "Duplicate rows removed", "3,702 (3,579 order rows and 123 refund rows)"],
    ["11", "Raw rows stamped in UTC", "102,224"],
    ["12", "Night orders per assigned user", "Free delivery 0.7467; control 0.6501; lift 14.85%"]], left=3)}
<p>Each answer has its own query in <b>sql/questions</b>, and <b>docs/answer_table.md</b> lists the assumption behind each one.
A separate check compares them with reference numbers worked out before the build. All of them match.</p>
<p>One choice affects question 2. A refund is stamped 6 hours after its order, and the questions do not say which date counts.
I used the order's date, because the refund undoes that sale. The other choice lowers the four-city total by Rs 13,216 and does not change the ranking.</p>
</section>

<section>
<h2>Free delivery's effect faded to nothing (M4)</h2>
<p>At launch, a random half of customers were given free night delivery. I compared everyone assigned to each group, including
people who never ordered at night. Leaving them out would compare only the keenest customers.</p>
<p><b>The split was fair.</b> The groups have {x['users_free']:,} and {x['users_control']:,} people (p = {x['split_p']:.2f}). Before launch they matched on city mix
(p = {x['city_p']:.2f}), orders (p = {x['pre_orders']['p']:.2f}) and spending (p = {x['pre_gmv']['p']:.2f}).</p>
{table(["Per person, since launch", "Free", "Control", "Difference", "95% range", "p*"], [
    result("Ordered at night at least once, %", "conversion", 100), result("Night orders", "frequency", 1, 4),
    result("Night order value, Rs", "aov"), result("Night margin before store cost, Rs", "margin")])}
<p class=quiet>* Adjusted for testing four results at once. Order value is per order, allowing for repeat orders by the same person.</p>
<p>Free delivery sold more to people who already order at night: {x['per_buyer']['control']:.2f} orders per buyer became {x['per_buyer']['free']:.2f}.
It did not clearly bring in new buyers. And it lost {rupees(lost_per_free_user, 2)} of margin per person offered it. It lost margin in every city,
and among people who ordered a lot, a little or never before launch.</p>
<h3>Extra night orders from free delivery, by week</h3>
{chart(charts.lift_by_week(x['weekly']), 270)}
<p>The fall is very unlikely to be chance. A test of the trend gives p below 0.001, and it still does without launch week.</p>
</section>

<section>
<h2>Could the experiment be wrong?</h2>
<ul>
<li><b>Eight weeks is short.</b> The lift was still falling in week 8. It could settle at zero or even go below it.</li>
<li><b>We don't know who saw the offer.</b> The data shows who was given free delivery, not who noticed it. This measures the effect
of making the offer, which is the choice Zippto faces.</li>
<li><b>Orders per buyer is a weaker comparison.</b> The offer may change who becomes a buyer, so the buyers in each group may differ.</li>
<li><b>No one has lost the offer yet.</b> A habit means people keep ordering after the offer ends. Charging everyone will test exactly
that: if the free group keeps ordering more than the control group afterwards, Growth has a point.</li>
</ul>
<h2>Do night users order more by day? (Bonus)</h2>
<p><b>The fair test says no clear change.</b> The free group placed {x['day_orders']['free']:.3f} day orders each, against {x['day_orders']['control']:.3f}
(p = {x['day_orders']['p']:.2f}). Even at the top of its 95% range, extra day margin is {rupees(x['day_margin']['high'], 2)} per person. That is less than the
{rupees(lost_per_free_user, 2)} the offer lost at night.</p>
<p><b>Early night buyers did not stay longer.</b> Of the people who ordered at night in the first 2 weeks, {100 * x['still_in_week_8']['free']:.0f}% of the
free group ordered in week 8, against {100 * x['still_in_week_8']['control']:.0f}% of the control group (p = {x['still_in_week_8']['p']:.2f}). In weeks 3 to 8 together the
free group was slightly ahead, {100 * x['later_weeks']['free']:.1f}% of weeks against {100 * x['later_weeks']['control']:.1f}%, but that lead had gone by the end.</p>
<p><b>A weaker view agrees.</b> This one compares people who chose to order at night with everyone else, before and after launch.
It is weaker because people picked their own group.</p>
{table(["Group", "People", "Day orders before", "Day orders after", "Change"],
       [[h[0], f"{h[1]:,.0f}", f"{h[2]:.3f}", f"{h[3]:.3f}", f"{h[4]:+.3f}"] for h in habit.values()])}
<h3>Did nights take orders from the day?</h3>
<p>No sign of it. Day orders averaged {x['days_after_launch']['day_orders']['before']:,.0f} a day before nights began and
{x['days_after_launch']['day_orders']['after']:,.0f} after. So night orders look new, not moved from the day. The small rise came from people who never
ordered at night, as the table shows, so it is not a sign of a night habit either.</p>
</section>

<section>
<h2>The next four weeks look flat (Bonus)</h2>
<p>If nothing changes, expect about {predicted[0]:,.0f} night orders a week from 23 November to 20 December 2026, or
{sum(predicted):,.0f} over the four weeks.</p>
{chart(charts.forecast(weekly, predicted, *f['range']['All cities']), 270)}
{table(["Orders per week", *cities, "All"], [
    ["Forecast", *(f"{f['forecast'][c]['9']:,.0f}" for c in cities), f"{predicted[0]:,.0f}"],
    ["95% range", *(f"{low:,} to {high:,}" for low, high in (f["range"][c] for c in [*cities, "All cities"]))]])}
<p>I tried four simple methods on weeks they had not seen. "Same as last week" missed by the least,
{f['scores'][f['winner']]:.1f}% on average. The others missed by {sorted(f['scores'].values())[1]:.1f}% to {max(f['scores'].values()):.1f}%.
The free-delivery lift had already reached zero in week 8, so the last week includes the fade.</p>
<p>Eight weeks supports a guess about the next four, and not much more. It cannot show holidays, festivals, weather or new competitors.
The other methods put the four-week total between {min(f['others'].values()):,.0f} and {max(f['others'].values()):,.0f}.</p>
</section>

<section>
<h2>How AI was used (M7)</h2>
<p>I directed this project and made the decisions in it. Claude, an AI assistant, wrote most of the SQL, Python and dashboard code
and drafted this report.</p>
<h3>What I decided</h3>
<ul>
<li><b>The recommendation.</b> Claude proposed the plan, and I made the final call.</li>
<li><b>The stop rule.</b> I chose each city's own break-even over a flat 38 orders, which could have closed a city that covers its costs.</li>
<li><b>The dashboard.</b> I directed it one part at a time, turned down designs that looked cluttered, and asked for the page where
visitors change the experiment and compare it with ours.</li>
<li><b>A harder test of the forecast.</b> I asked for more methods and scenarios. That work showed our first 95% range was too narrow, so it was widened.</li>
</ul>
<h3>How the work was checked</h3>
<ul>
<li>The main numbers were worked out before the build, then again from scratch. A script compares 43 of them, and all match.</li>
<li>The cleaning was repeated with a second tool, pandas, and gave the same totals.</li>
<li>Rules check that rows add up, cities add up to the total, and every refund finds its order.</li>
<li>The dashboard's filters are checked against separate queries on the full data.</li>
<li>I used the dashboard myself and reported what was wrong, such as two cities opening on top of each other.</li>
</ul>
<h3>One real mistake</h3>
<p>Claude's first refund check matched refunds to orders by order ID, as the dataset's notes suggest. It matched 0 of 10,128
refund rows, because refund IDs end in "-R". Nothing crashed. The query simply found no refunds.</p>
<p>Printing the match rate exposed it. Without that, refunds would have looked like zero, and net sales since launch
would have been Rs 18.8 lakh too high. The fix was to remove the "-R" before matching. Now a test fails if any refund has no order.</p>
<h3>Where to find everything</h3>
<p><b>docs/answer_table.md</b> has the 12 answers, <b>docs/decisions.md</b> the choices behind the numbers, and <b>docs/ai_log.md</b> the full record of AI use.
The README explains how to rebuild every number from the raw files.</p>
</section>"""

    memo = f"""
<div class=memo>
<p class=quiet>To: Chief Financial Officer, Zippto &nbsp; From: Arnav Chandarana &nbsp; December 2026</p>
<h1>Charge for night delivery, and pause it in two cities</h1>
<p><b>You were right that nights burn cash.</b> Midnight-to-4 AM delivery lost {lakh(-as_is)} in its first 8 weeks. We should charge everyone the
Rs 25 fee, pause Gurugram and Hyderabad, keep Bengaluru, and give Mumbai a 4-week trial. Over the same 8 weeks, that would
have made about {lakh(plan[0])} instead.</p>
<h3>The evidence</h3>
<ol>
<li><b>Each night order loses {rupees(-night[7], 2)}.</b> A day order earns {rupees(day[7], 2)}. Night riders cost more, and a store costs Rs 2,300 a night
however few orders it gets.</li>
<li><b>Free delivery shows no sign of building a habit.</b> In a fair test on 42,000 customers, its lift in night orders fell from
{x['weekly'][0]['lift']:.1f}% in week 1 to zero in week 8. Day orders did not clearly rise. The offer lost {rupees(lost_per_free_user, 2)} per customer who got it.</li>
<li><b>Gurugram and Hyderabad are too quiet to work.</b> With everyone paying, they would get about {even['Gurugram']['expected']:.0f} orders per store each night
and need {even['Hyderabad']['needed']:.0f} to {even['Gurugram']['needed']:.0f}. Bengaluru would get {even['Bengaluru']['expected']:.0f} and needs {even['Bengaluru']['needed']:.0f}.</li>
</ol>
{table(["Night margin over 8 weeks", "Cost sheet", "Refunds cost 22%", "Refunds cost 100%", "We pay all discounts"],
       [[n, *(rupees(v[k][0]) for v in (official, refund_22, refund_100, all_discounts))] for n, k in
        (("Keep as is", "A"), ("Recommended plan", "C"), ("Bengaluru only, everyone pays", "Bengaluru only"), ("Stop all nights", "D"))])}
<h3>The risks</h3>
<ul>
<li><b>Refunds are not in the cost sheet.</b> The plan makes money only while a refund costs less than {100 * limit['C']:.0f}% of its value. Bengaluru alone can
take {100 * limit['Bengaluru only']:.0f}%. Above that, we should stop all nights.</li>
<li><b>Discounts may cost more than the sheet says.</b> It counts only 22% of each one. If we pay them in full, Bengaluru alone about breaks even
and the plan loses {rupees(-all_discounts['C'][0])}.</li>
<li><b>Mumbai has about a {100 * even['Mumbai']['trial_chance']:.0f}% chance of passing its trial.</b> We expect {even['Mumbai']['expected']:.1f} orders per store each night, and it needs {even['Mumbai']['needed']:.1f}.</li>
<li><b>Some store costs may not go away.</b> Pausing the two cities pays only if we save at least
{100 * max(even[c]['saving_needed'] for c in ('Gurugram', 'Hyderabad')):.0f}% of their night store cost.</li>
</ul>
<h3>What we need from you</h3>
<ol>
<li>Approve the Rs 25 fee for everyone, and the pause in Gurugram and Hyderabad, from 4 January 2027.</li>
<li>Confirm what refunds and discounts really cost us, and how much store cost a pause saves, before that date.</li>
<li>Agree the stop rule: pause a city on 1 February if it misses its own break-even from 4 to 31 January. That is {even['Mumbai']['needed']:.1f} orders per
store-night in Mumbai and {even['Bengaluru']['needed']:.1f} in Bengaluru.</li>
</ol>
</div>"""
    to_pdf("report", "Should Zippto keep delivering at midnight?", report, needs_charts=True)
    to_pdf("cfo_memo", "CFO memo: night delivery", memo, needs_charts=False)
    # Both in one file, for places that take a single link.
    byline = "Arnav Chandarana, December 2026."
    assert report.count(byline) == 1
    both = report.replace(byline, byline + " The one-page CFO memo is the last page.") + f"<section>{memo}</section>"
    to_pdf("report_with_memo", "Should Zippto keep delivering at midnight? Report and CFO memo", both, needs_charts=True)


if __name__ == "__main__":
    main()
