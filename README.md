# Zippto Night Owl

Work in progress for India AI Open, Round 2, Data Analyst (Build).

**The question:** does midnight-to-4 AM delivery burn cash, build a habit, or both?

## Set up

Use Python 3.11. Put the supplied dataset files in `data/raw/`, then run:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe tests\check_setup.py
```

If `py -3.11` says no runtime was found, run `py -0` to see the name of your Python 3.11 and use that instead, for example `py -V:Astral/CPython3.11.15`.
