#!/usr/bin/env bash
# Run the benchmark for the HeFQUIN dev and release versions, and build
# a results page for each.
#
#   config/config_hefquin_dev.yaml       -> docs/dev/
#   config/config_hefquin_releases.yaml  -> docs/releases/
#
# For each configuration, it copies it to config/config.yaml, installs
# its HeFQUIN versions, runs the benchmark, and writes the explorer.
# Runs already done are not repeated.
#
# config/config.yaml is restored when the script ends, also after a
# failure or Ctrl-C.
#
# Usage: scripts/run_hefquin.sh   (from the project root)

set -euo pipefail

# Snakemake rebuilds every working directory, and recomputes the
# reference answers, when queries/README.md is newer than them. Git
# gives the file a new time on every checkout, so make it older than
# any working directory. Only its time changes, not its contents.
touch -d @0 queries/README.md

backup=$(mktemp)
cp config/config.yaml "$backup"
trap 'cp "$backup" config/config.yaml && rm -f "$backup"' EXIT

run() {
  local config=$1 site=$2 title=$3

  echo "== $config -> $site"

  # Only one endpoint can run at a time. Ignore already stopped ones.
  #python3 scripts/endpoint.py stop fedshop200 || true
  #python3 scripts/endpoint.py stop largerdfbench || true

  cp "$config" config/config.yaml
  python3 engines/hefquin.py

  # Runs are shared between the configurations and not repeated.
  # The explore sites are regenerated every time.
  python3 scripts/endpoint.py start fedshop200
  snakemake -c1 --rerun-incomplete --forcerun evaluate fedshop200
  #python3 scripts/endpoint.py stop fedshop200

  #python3 scripts/endpoint.py start largerdfbench
  #snakemake -c1 --rerun-incomplete --forcerun evaluate largerdfbench
  #python3 scripts/endpoint.py stop largerdfbench

  snakemake -c1 summary
  python3 scripts/hefquin_explore.py --to "$site" --title "$title"

  #echo "== $config done: ran both federations, built the summary," \
  #     "and wrote the explorer to $site/index.html"
}

run config/config_hefquin_dev.yaml docs/dev "HeFQUIN: development versions"
#run config/config_hefquin_releases.yaml docs/releases "HeFQUIN: releases"
