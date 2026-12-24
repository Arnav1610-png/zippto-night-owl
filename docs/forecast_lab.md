# Can the night forecast be better, and what if things change?

Written by `analysis/forecast_lab.py`. Do not edit by hand. Ranges are 95%.

## The answer

- **Keep the simple method.** "Same as last week" says 3,538 night orders a week. None of the seven other methods beats it by more than luck explains.
- **Its range had to be wider.** The range we first published was 3,427 to 3,649. It would hold the answer about 76% of the time, not 95%. The published range is now **3,330 to 3,680**.
- **The best scenario is our plan.** Bengaluru and Mumbai, with everyone paying, make Rs 0.33 lakh in 4 weeks (0.12 to 0.55). Bengaluru brings in 0.32 of that.
- **Mumbai's trial is close to a coin toss.** This forecast gives it a 57% chance, and `decision.md` gives 36%. We can't tell which is right before the trial.

![Methods](images/forecast_lab_methods.svg)

## The methods

The methods and the rule for winning were fixed and committed before any new method was scored (commit `977442f`). Each method stood at the end of weeks 3 to 7 and predicted up to 4 weeks ahead: 14 predicted weeks in 4 cities.

| Method | Average miss, each city and week | 1 week ahead | 2 | 3 | 4 | Miss, all cities | Leans | Its 95% range held, all cities | Its 95% range held, each city |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Count model | 3.2% | 2.8% | 3.1% | 3.8% | 3.7% | 2.3% | 1.9% too low | 12 of 14 | 52 of 56 |
| Average of four | 3.2% | 3.1% | 3.5% | 2.9% | 3.6% | 2.0% | 1.5% too high | 12 of 14 | 52 of 56 |
| Smoothing | 3.8% | 3.5% | 4.2% | 3.2% | 4.7% | 2.7% | 2.0% too high | 13 of 14 | 54 of 56 |
| **Same as last week** | 3.9% | 3.6% | 4.4% | 3.3% | 4.6% | 2.6% | 1.8% too high | 13 of 14 | 54 of 56 |
| Fading offer | 4.1% | 3.6% | 4.0% | 4.8% | 4.8% | 2.4% | 2.1% too low | 12 of 14 | 51 of 56 |
| New and returning customers | 4.4% | 4.0% | 4.3% | 4.3% | 6.0% | 4.1% | 4.1% too high | 12 of 14 | 53 of 56 |
| Average of last 4 weeks | 4.9% | 4.3% | 4.6% | 5.0% | 7.0% | 4.5% | 4.5% too high | 12 of 14 | 52 of 56 |
| Straight line | 7.3% | 4.4% | 6.5% | 9.6% | 12.8% | 5.2% | 4.5% too low | 14 of 14 | 54 of 56 |

- **What luck can do.** In 4,000 made-up histories, the best of seven rivals that are no better still leads by 2.5 points in 1 of 20. The biggest real lead is 0.7 points (count model), and that method was better from only 2 of the 5 starting points.
- **What is possible.** Even someone who knew every rule and every night customer would miss by about 2.8%, because the nights people pick are chance. The simple method misses by 3.9%, so there are only 1.1 points to gain.
- **What this test can't do.** The lucky gap is bigger than those 1.1 points, so 8 weeks could not prove any method better, not even a perfect one. If orders follow the rules below, the count model should really be better by about 1.6 points, yet this test would show it only 6% of the time. Judged as the only rival, it would still need a lead of 1.0.
- **The simple method was a bit lucky.** In histories like ours it misses by 4.8% on average. The published 3.1% comes from 10 of these 14 tests and leaves out its worst start, week 3.

## The range

![Range](images/forecast_lab_range.svg)

"Same as last week" copies one week, so it copies that week's luck too, and then the next week brings its own. A range must cover both.

| | Bengaluru | Mumbai | Gurugram | Hyderabad | All cities |
|---|---:|---:|---:|---:|---:|
| Forecast, orders a week | 1,223 | 1,111 | 619 | 585 | 3,538 |
| First published range | 1,159 to 1,287 | 1,028 to 1,194 | 569 to 669 | 538 to 632 | 3,427 to 3,649 |
| How often that would hold | 78% | 91% | 85% | 83% | 76% |
| **Published now, for any of the 4 weeks** | **1,110 to 1,320** | **1,010 to 1,200** | **540 to 680** | **510 to 650** | **3,330 to 3,680** |
| Exact range, 23-29 Nov | 1,120 to 1,316 | 1,013 to 1,198 | 548 to 685 | 515 to 648 | 3,355 to 3,677 |
| Exact range, 30 Nov-6 Dec | 1,115 to 1,305 | 1,014 to 1,191 | 544 to 679 | 512 to 644 | 3,339 to 3,663 |
| Exact range, 7-13 Dec | 1,110 to 1,306 | 1,006 to 1,188 | 540 to 681 | 509 to 645 | 3,328 to 3,658 |
| Exact range, 14-20 Dec | 1,111 to 1,303 | 1,006 to 1,187 | 542 to 678 | 508 to 642 | 3,330 to 3,652 |
| Exact range, 4 weeks added up | 4,530 to 5,148 | 4,116 to 4,683 | 2,224 to 2,658 | 2,098 to 2,525 | 13,492 to 14,509 |

The rule behind the first range was not wrong, but it learned from 10 overlapping tests. By luck they went well: the same rule gives a range this narrow in only 4% of histories. The new range leans down a little, because the last of the free-delivery effect is still fading.

The new range is on page 9 of `report/report.pdf` (chart and table), on the forecast tile of the dashboard's first page, in `habit_and_forecast.md` and in `app/data/results.json`. The forecast itself did not change.

## The best scenario: our plan

![Our plan](images/forecast_lab_plan.svg)

Only Bengaluru and Mumbai stay open at night, and everyone pays Rs 25. 23 November to 20 December 2026. Orders are for an average week, and margin is for all 4 weeks, in lakh rupees after Rs 2,300 for each store and night.

| City | Orders a week | Orders per store each night | Needed to pay for the store | Margin, Rs lakh |
|---|---:|---:|---:|---:|
| Bengaluru | 1,171 (1,125 to 1,220) | 41.8 | 37.2 | 0.32 (0.17 to 0.47) |
| Mumbai | 1,044 (1,001 to 1,089) | 37.3 | 37.1 | 0.01 (-0.13 to 0.15) |
| **Both together** | 2,215 (2,145 to 2,289) | 39.5 | 37.2 | 0.33 (0.12 to 0.55) |

- **Why it is the best:** every other version we tried loses money, from Rs 1.84 to 5.09 lakh in the same 4 weeks. They are in `app/data/forecast_scenarios.json`.
- **Bengaluru carries it.** Alone it would do almost as well. It can lose 11% of its orders before it stops making money (8% to 14%). Mumbai has no room at all: 0.4%.
- **What we measured:** what people do when they pay, from the half that always paid.
- **The assumption that matters most:** the free half orders like the paying half once it has to pay, and pausing a city saves its whole store cost.
- The plan is worked out with the count model, because "Same as last week" can't say what paying customers would do.

### Mumbai's trial, 4 to 31 January 2027

Mumbai needs 37.1 orders per store each night. This forecast expects 37.3 (35.8 to 38.9), a 57% chance. `decision.md` expects 36.7, a 36% chance.

The two differ by half an order a night. `decision.md` uses only Mumbai's paying half. This forecast also learns from the free half, after taking out the free-delivery effect. It assumes that effect is the same in every city. If it was really stronger in Mumbai, which the data can neither show nor rule out, the lower number is the better one: with 36.7 as the middle, this forecast would say 29%. So we can't tell, and that is the reason to run the trial.

## Why we think orders are chance around a steady level

- The paying group's weekly orders in each city move no more than chance would move them (p = 0.28), with no clear trend (p = 0.23).
- One store's orders from night to night spread 1.02 times as much as pure chance would (1 is exactly chance). Weekdays don't differ (p = 0.23).
- First-time night customers fell every week, but that is not a warning. About 9,300 night customers who each order at a steady pace would give the same fall while orders stay level:

| Week | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| First-time night customers | 3,191 | 2,042 | 1,393 | 870 | 602 | 406 | 289 | 175 |
| Expected from a steady pace | 3,219 | 2,040 | 1,328 | 880 | 589 | 398 | 271 | 185 |

## What could make this wrong

- **8 weeks can't show everything.** Festivals, weather, winter and new competitors are not in the forecast, because the data can't separate them. A range for "nothing unusual happens" does not cover them.
- **The ranges trust the steady-level rules.** In the 14 real tests, the simple method's range held 13 times and the count model's 12 times. All the misses are the same busy week, 2 to 8 November. The tests are few and overlap, so we can't tell if the ranges are a little too narrow.
- **The count model may lean low.** In the real tests it guessed 1.9% too few orders on average. If that goes on, our plan will turn out slightly better than shown here, and Mumbai's chance higher.
- **Nobody has lost the free offer.** Our plan and the trial both trust that people who start paying act like people who always paid.
- **January is far away.** The trial starts 6 weeks after the data ends.
- **Pausing a city may not save the full Rs 2,300** for each store and night. Our plan's result depends on it.
- **Margins follow the cost sheet:** 22% of each discount, and no refunds. `decision.md` shows how much higher costs change the picture.

## How the ranges are made

We make 4,000 to 6,000 histories that follow the same rules as the real one: a steady level in each city, one fade of the free-delivery effect, and two kinds of luck (how many night customers land in each half, and which nights they pick). The method then forecasts each of them, and we measure how far off it is. The range covers 95% of those misses. The random numbers start from a fixed seed, so every run gives the same result.
