"""Run the 12 question queries and write docs/answer_table.md. Run analysis/margin.py first."""
import os
from pathlib import Path

import duckdb

ROOT = Path(__file__).parents[1]
os.chdir(ROOT)


def run_question(con, number):
    """Return the question, the assumption, the column names and the result rows."""
    sql = Path(f"sql/questions/q{number:02d}.sql").read_text(encoding="utf-8")
    lines = sql.splitlines()
    question = lines[0].removeprefix("-- Question: ")
    assumption = lines[1].removeprefix("-- Assumption: ")
    result = con.execute(sql)
    columns = [c[0] for c in result.description]
    return question, assumption, columns, result.fetchall()


def show(value):
    return f"{value:,}" if not isinstance(value, str) else value


def main():
    con = duckdb.connect("data/zippto.duckdb", read_only=True)
    lines = ["# Answers to the 12 questions", "",
             "Written by `analysis/questions.py`. Do not edit by hand. Money is in rupees.", "",
             "| Q | Question | Answer | Query | Assumption |", "|---:|---|---|---|---|"]
    for n in range(1, 13):
        question, assumption, columns, rows = run_question(con, n)
        answer = "<br>".join(
            "; ".join(f"{c}: {show(v)}" for c, v in zip(columns, row)) for row in rows)
        lines.append(f"| {n} | {question} | {answer} | [q{n:02d}.sql](../sql/questions/q{n:02d}.sql) | {assumption} |")
        print(n, answer.replace("<br>", " | "))
    Path("docs/answer_table.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
