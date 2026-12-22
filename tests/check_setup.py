"""Check that DuckDB runs here and can read every row of orders.csv."""
from pathlib import Path

import duckdb

ORDERS = Path(__file__).parents[1] / "data" / "raw" / "orders.csv"

# Read everything as text: the file mixes two time formats, and letting DuckDB
# guess a type could hide that before we have dealt with it.
rows = duckdb.sql(
    f"SELECT count(*) FROM read_csv('{ORDERS.as_posix()}', all_varchar = true)"
).fetchall()[0][0]

print(f"DuckDB {duckdb.__version__} read {rows:,} raw rows from orders.csv")
