"""Build the clean tables and write docs/data_quality.md."""
import os
from pathlib import Path

import duckdb

ROOT = Path(__file__).parents[1]
os.chdir(ROOT)  # the SQL files use paths that start at the project folder


def main():
    con = duckdb.connect("data/zippto.duckdb")
    con.execute(Path("sql/01_clean.sql").read_text(encoding="utf-8"))
    checks = con.execute(Path("sql/01_quality_checks.sql").read_text(encoding="utf-8")).fetchall()

    def count(sql):
        return con.execute(sql).fetchone()[0]

    # Each step of the cleaning, in the order it happens.
    raw = count("SELECT count(*) FROM raw_orders")
    unique = count("SELECT count(*) FROM orders_unique")
    tests = count("SELECT count(*) FROM orders_unique WHERE is_test")
    cancelled = count("SELECT count(*) FROM orders_unique WHERE NOT is_test AND status = 'CANCELLED'")
    refunds = count("SELECT count(*) FROM orders_unique WHERE NOT is_test AND status = 'REFUNDED'")
    delivered = count("SELECT count(*) FROM orders")
    steps = [
        ("Repeated rows removed", raw - unique),
        ("Test orders removed", tests),
        ("Cancelled orders left out", cancelled),
        ("Refund rows moved to their own table", refunds),
    ]

    lines = [
        "# Data quality",
        "",
        "Written by `analysis/clean.py`. Do not edit by hand.",
        "",
        "## Cleaning path",
        "",
        "| Step | Rows | Before | After |",
        "|---|---:|---:|---:|",
    ]
    left = raw
    for name, rows in steps:
        lines.append(f"| {name} | {rows:,} | {left:,} | {left - rows:,} |")
        left -= rows
    lines += [
        "",
        f"Delivered orders counted directly in the clean table: **{delivered:,}**.",
        "",
        "## What each problem would have cost",
        "",
        "| # | Issue | How we found it | Rows affected | Fix | Published number | If ignored | Correct |",
        "|---:|---|---|---:|---|---|---:|---:|",
    ]
    for n, issue, found, rows, fix, answer, wrong, right in checks:
        whole = "orders, all" in answer
        wrong, right = (f"{float(v):,.0f}" if whole else f"{float(v):,.2f}" for v in (wrong, right))
        lines.append(f"| {n} | {issue} | {found} | {rows:,} | {fix} | {answer} | {wrong} | {right} |")
    lines += ["", "For row 10, \"rows affected\" counts stores, not orders.", ""]
    Path("docs/data_quality.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    con.close()


if __name__ == "__main__":
    main()
