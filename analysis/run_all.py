"""Rebuild everything from the raw files, in order."""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
STEPS = ["clean", "margin", "questions", "experiment", "decision", "forecast", "build_app_data"]

for step in STEPS:
    print(f"Running {step}.py", flush=True)
    subprocess.run([sys.executable, str(HERE / f"{step}.py")], check=True, stdout=subprocess.DEVNULL)
print("Done. Results are in docs/ and app/data/.")
