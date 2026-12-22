"""Write the small files the dashboard and the report use. Run the other analysis scripts first."""
import json
import os
from pathlib import Path

import duckdb

import decision
import experiment
import forecast

ROOT = Path(__file__).parents[1]
os.chdir(ROOT)


def plain(value):
    """Turn numpy and pandas values into ordinary numbers so JSON can store them."""
    if hasattr(value, "to_dict"):
        value = value.to_dict()
    if isinstance(value, dict):
        return {str(k): plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(v) for v in value]
    return value.item() if hasattr(value, "item") else value


def main():
    con = duckdb.connect("data/zippto.duckdb")
    results = plain({
        "experiment": experiment.run(con),
        "decision": decision.run(con),
        "forecast": forecast.run(con),
    })
    con.execute(Path("sql/07_dashboard.sql").read_text(encoding="utf-8"))
    con.close()
    Path("app/data/results.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    for file in sorted(Path("app/data").iterdir()):
        print(f"{file.name}: {file.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
