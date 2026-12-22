#!/usr/bin/env python3
"""
Show the progress of scripts/run_hefquin.sh, refreshed every 5
seconds. Press Ctrl-C to stop.

For each HeFQUIN configuration, it shows a bar for each version in
each federation and repetition, and a total.
The queue line counts every run of both configurations once, since
a version in both runs only once. It also gives a rough estimate of
the time left and the last run.

The exit codes are those of the runs, not their outcome: a run that
exits with 0 can still give wrong answers.

Usage: python3 scripts/hefquin_progress.py
"""
import csv
import time
from datetime import datetime
from pathlib import Path

import yaml

# Not imported from common.py, which reads config/config.yaml
ROOT = Path(__file__).resolve().parents[1]
FORMS = {"as-written": "svc", "service-iri": "pure", "gp-aware": "jou", "result-aware": "uoj"}

# In the order of scripts/run_hefquin.sh
CONFIGS = ["config/config_hefquin_dev.yaml", "config/config_hefquin_releases.yaml"]
REFRESH = 5
WIDTH = 25
# The pace of the runs is taken from the runs of the last hour
RECENT = 3600


def bar(done, total):
    filled = WIDTH * done // total if total else 0
    percent = 100 * done // total if total else 0
    return f"[{'#' * filled}{'-' * (WIDTH - filled)}] {done:>5}/{total:<5} {percent:>3}%"


def duration(seconds):
    m = int(seconds // 60)
    if m >= 60:
        return f"{m // 60} h {m % 60:02d} min"
    return f"{m} min" if m else f"{seconds:.0f} s"


def runs(rep):
    """The runs of a repetition: {(query, form, engine): row}."""
    runs_csv = rep / "runs" / "runs.csv"
    if not runs_csv.exists():
        return {}
    with open(runs_csv, newline="", encoding="utf-8") as f:
        return {(r["query"], r["form"], r["engine"]): r for r in csv.DictReader(f)}


def show():
    now = time.time()
    running = None
    done = {}  # repetition -> its runs, read once
    queue = set()  # (repetition, query, form, version) of every run
    lines = [f"HeFQUIN progress, {datetime.now():%Y-%m-%d %H:%M:%S} (every {REFRESH} s, Ctrl-C to stop)"]

    for name in CONFIGS:
        config = yaml.safe_load((ROOT / name).read_text())
        engines = config["engines"]["list"]
        width = max(len(e) for e in engines)
        output = ROOT / config["output"]
        lines += ["", name]
        header = len(lines) - 1
        config_done = config_total = 0
        for fed, f in config["federations"].items():
            # The queries that scripts/workdir.py copies into each
            # repetition
            queries = [(q.stem, FORMS[w]) for w in f["workloads"]
                       for q in sorted((ROOT / "queries" / fed / w).glob("*.rq"))]
            for i in range(1, f["repetitions"] + 1):
                rep = output / fed / f"r{i}"
                if rep not in done:
                    done[rep] = runs(rep)
                lines.append(f"  {fed} r{i}")
                for e in engines:
                    mine = [done[rep][(q, form, e)] for q, form in queries if (q, form, e) in done[rep]]
                    ok = sum(r["exit"] == "0" for r in mine)
                    timeout = sum(r["exit"] in ("124", "137") for r in mine)
                    error = len(mine) - ok - timeout
                    lines.append(f"    {e:<{width}}  {bar(len(mine), len(queries))}"
                                 f"  exit 0: {ok}, error: {error}, timeout: {timeout}")
                    config_done += len(mine)
                    config_total += len(queries)
                    queue.update((rep, q, form, e) for q, form in queries)
        lines.append(f"  Total  {bar(config_done, config_total)}")
        # run_hefquin.sh runs the configurations in order, so the
        # first one with runs left is the one running
        if running is None and config_done < config_total:
            running = name
            lines[header] += "  <- running"

    # Every run of the queue once, also when both configurations have it
    ended = sorted((float(r["end"]), float(r["start"]), f"{rep.parent.name} {rep.name} {q}-{form} {e}", r["exit"])
                   for rep, q, form, e in queue
                   for r in [done[rep].get((q, form, e))] if r)
    left = len(queue) - len(ended)
    recent = [x for x in ended if x[0] > now - RECENT]
    if not left:
        estimate = "all done"
    elif len(recent) > 1:
        pace = (recent[-1][0] - recent[0][0]) / (len(recent) - 1)
        estimate = f"roughly {duration(left * pace)} left, at {pace:.1f} s per run"
    else:
        estimate = "no runs in the last hour to estimate the time left"
    lines += ["", f"Queue  {bar(len(ended), len(queue))}  {estimate}"]
    if ended:
        end, start, run, code = ended[-1]
        lines.append(f"Last run: {run}, exit {code}, {end - start:.1f} s, ended {duration(now - end)} ago")
    print("\033[H\033[2J" + "\n".join(lines), flush=True)  # clear the screen first


try:
    while True:
        show()
        time.sleep(REFRESH)
except KeyboardInterrupt:
    pass
