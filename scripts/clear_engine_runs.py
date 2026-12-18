#!/usr/bin/env python3
"""
Clear the runs of one or more engines, so that the benchmark runs
them again.

For each engine, in every repetition, it deletes:

  - its rows in runs.csv
  - its answer and error files
  - its .done file

Usage: python3 scripts/clear_engine_runs.py ENGINE...

Example: python3 scripts/clear_engine_runs.py hefquin-main
"""

import csv
import io
import sys

from common import CONFIG, path

engines = set(sys.argv[1:])
if not engines:
    sys.exit(__doc__.strip().split("Usage: ")[-1])

for fed in CONFIG["federations"]:
    for runs in sorted(path("output").glob(f"{fed}/r*/runs")):
        runs_csv = runs / "runs.csv"
        if not runs_csv.exists():
            continue
        with open(runs_csv, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        to_remove = [r for r in rows if r["engine"] in engines]
        for r in to_remove:
            for ext in ("json", "err"):
                (runs / f"{r['query']}-{r['form']}-{r['engine']}.{ext}").unlink(missing_ok=True)
        for e in engines:
            (runs / f"{e}.done").unlink(missing_ok=True)
        out = io.StringIO()
        w = csv.DictWriter(out, fieldnames=["query", "form", "engine", "exit", "start", "end"], lineterminator="\n")
        w.writeheader()
        w.writerows(r for r in rows if r["engine"] not in engines)
        runs_csv.write_text(out.getvalue(), encoding="utf-8")
        print(f"{runs.parent}: removed {len(to_remove)} runs")
