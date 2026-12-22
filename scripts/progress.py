#!/usr/bin/env python3
"""
Show the progress of the runs as a bar for each federation and
repetition, refreshed every 5 seconds. Press Ctrl-C to stop.

Only the engines in engines.list of config/config.yaml are counted.

Usage: python3 scripts/progress.py
"""
import csv
import time

import yaml

from common import ROOT

WIDTH = 30


def show():
    # Read the configuration every time: scripts/run_hefquin.sh
    # switches it between runs
    config = yaml.safe_load(open(ROOT / "config" / "config.yaml"))
    engines = set(config["engines"]["list"])
    output = ROOT / config["output"]
    for fed, f in config["federations"].items():
        for i in range(1, f["repetitions"] + 1):
            rep = output / fed / f"r{i}"
            # Every engine runs every query of the repetition
            total = len(list((rep / "queries").glob("*.rq"))) * len(engines)
            done = 0
            runs_csv = rep / "runs" / "runs.csv"
            if runs_csv.exists():
                with open(runs_csv, newline="", encoding="utf-8") as fh:
                    done = sum(r["engine"] in engines for r in csv.DictReader(fh))
            filled = WIDTH * done // total if total else 0
            percent = 100 * done // total if total else 0
            bar = "#" * filled + "-" * (WIDTH - filled)
            print(f"{fed:<14} r{i:<3} [{bar}] {done:>5}/{total:<5} {percent:>3}%")


try:
    while True:
        print("\033[H\033[2J", end="")  # clear the screen
        show()
        time.sleep(5)
except KeyboardInterrupt:
    pass
