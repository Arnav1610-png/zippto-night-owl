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
