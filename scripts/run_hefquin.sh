#!/usr/bin/env bash
# Wrapper that builds the HeFQUIN dev and release pages in one go.
#
#   config/config_hefquin_dev.yaml       -> docs/dev/
#   config/config_hefquin_releases.yaml  -> docs/releases/
#
# For each configuration, it installs the HeFQUIN versions, runs both
# federations, builds the summary, and writes the explorer.
#
# config/config.yaml is left with the last configuration.
#
# Usage: scripts/run_hefquin.sh   (from the project root)

set -euo pipefail

run() {
  local config=$1 site=$2 title=$3

  echo "== $config -> $site"

  # Only one endpoint can run at a time. Ignore already stopped ones.
  python3 scripts/endpoint.py stop fedshop200 || true
  python3 scripts/endpoint.py stop largerdfbench || true

  cp "$config" config/config.yaml
  python3 engines/hefquin.py

  # Runs are shared between the configurations and never repeated.
  # Evaluation is forced so that the results hold exactly the versions
  # of this configuration. It needs the endpoint, so it runs here.
  python3 scripts/endpoint.py start fedshop200
  snakemake -c1 --rerun-incomplete --forcerun evaluate fedshop200
  python3 scripts/endpoint.py stop fedshop200

  python3 scripts/endpoint.py start largerdfbench
  snakemake -c1 --rerun-incomplete --forcerun evaluate largerdfbench
  python3 scripts/endpoint.py stop largerdfbench

  snakemake -c1 summary
  rm -rf "$site"
  python3 scripts/hefquin_explore.py --to "$site" --title "$title"

  echo "== $config done: ran both federations, built the summary," \
       "and wrote the explorer to $site/index.html"
}

run config/config_hefquin_dev.yaml docs/dev "HeFQUIN: development versions"
run config/config_hefquin_releases.yaml docs/releases "HeFQUIN: releases"
