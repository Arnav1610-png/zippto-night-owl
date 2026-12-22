# Data quality

Written by `analysis/clean.py`. Do not edit by hand.

## Cleaning path

| Step | Rows | Before | After |
|---|---:|---:|---:|
| Repeated rows removed | 3,702 | 340,249 | 336,547 |
| Test orders removed | 900 | 336,547 | 335,647 |
| Cancelled orders left out | 8,661 | 335,647 | 326,986 |
| Refund rows moved to their own table | 10,005 | 326,986 | 316,981 |

Delivered orders counted directly in the clean table: **316,981**.

## What each problem would have cost

| # | Issue | How we found it | Rows affected | Fix | Published number | If ignored | Correct |
|---:|---|---|---:|---|---|---:|---:|
| 1 | Two time zones in one column | Times ending in Z are UTC; they all come from legacy_pos | 102,224 | Add 5h30m to the UTC rows | Night share of orders since launch, % | 13.76 | 16.89 |
| 2 | 13 spellings of 4 cities | Listed every distinct value; checked against the store's city | 102,359 | Map each spelling to one of 4 names | Bengaluru GMV since launch, Rs (only rows spelled "Bengaluru") | 22,884,889.74 | 32,768,928.70 |
| 3 | Repeated orders | More than one row with the same order_id | 3,702 | Keep one row per order_id | Delivered orders, all 16 weeks | 320,442 | 316,981 |
| 4 | Test orders | is_test is True; all are Rs 1 from customer C_TEST_QA | 900 | Remove | Average order value, all 16 weeks, Rs | 565.15 | 566.69 |
| 5 | Cancelled orders carry a sales value | status is CANCELLED but gmv is not zero | 8,661 | Leave out of delivered orders | GMV, all 16 weeks, Rs | 184,475,817.77 | 179,631,206.20 |
| 6 | Refund IDs do not match order IDs | Joining on order_id matches no refunds, because refund IDs end in -R | 10,005 | Remove -R before joining | Net GMV since launch, Rs | 97,003,805.44 | 95,121,024.41 |
| 7 | Refunds are stamped 6 hours late (day or night) | Compared each refund's time with its order's time | 4,303 | Use the order's hour | Night refund rate since launch, % | 3.71 | 2.72 |
| 8 | Refunds are stamped 6 hours late (launch date) | Refund falls after launch, its order before | 33 | Use the order's date | Net GMV since launch, Rs | 95,107,808.25 | 95,121,024.41 |
| 9 | The promise differs: 15 minutes at night, 10 by day | Listed promised_minutes by day and night | 29,343 | Judge each order by its own promise | Night on-time since launch, % (if judged on 10 minutes) | 28.35 | 80.31 |
| 10 | Only 16 of 28 stores open at night | night_enabled in stores.csv | 12 | Charge the night cost to those 16 only | Night store cost since launch, Rs | 3,606,400.00 | 2,060,800.00 |

For row 10, "rows affected" counts stores, not orders.
