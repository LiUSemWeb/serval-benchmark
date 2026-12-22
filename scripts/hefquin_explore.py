#!/usr/bin/env python3
"""
Run scripts/explore.py for the HeFQUIN versions in engines.list.

Three things differ from running scripts/explore.py directly:

  - only the repetitions of the configuration are read, not every
    repetition in the output folder
  - only the versions in engines.list are shown: every other engine
    with results is passed to explore.py as --exclude
  - each version gets a color of its own: matplotlib's tab10, in the
    order of engines.list (explore.py draws every engine it does not
    know in the same gray)

Takes the same arguments as scripts/explore.py.

Usage: python3 scripts/hefquin_explore.py [--to DIR] [--title TEXT]
"""
import csv
import sys

from matplotlib import colormaps
from matplotlib.colors import to_hex

import explore
from common import CONFIG, path

engines = CONFIG["engines"]["list"]

# Only the repetitions of this configuration: the output folder may
# hold more, made by another configuration
all_repetitions = explore.repetitions
explore.repetitions = lambda output, fed: [
    d for d in all_repetitions(output, fed)
    if int(d.name[1:]) <= CONFIG["federations"][fed]["repetitions"]]

# The engines with results (summary/cases.csv, from "snakemake summary")
with open(path("output") / "summary" / "cases.csv", newline="", encoding="utf-8") as f:
    found = {r["engine"] for r in csv.DictReader(f)}
for e in sorted(found - set(engines)):
    sys.argv += ["--exclude", e]

# The engines in the order of engines.list, colored in tab10's order
colors = [to_hex(c) for c in colormaps["tab10"].colors]
explore.ENGINES = [(e, e, colors[i % len(colors)], "") for i, e in enumerate(engines)]
explore.main()
