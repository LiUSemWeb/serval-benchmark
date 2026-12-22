# Running SERVAL with HeFQUIN only

This guide runs the SERVAL benchmark with HeFQUIN only, and compares several versions of it. Each version is an engine
of its own: a GitHub release, or a branch built at its latest commit. For background on the benchmark, see
`README.md`.

The results are published as two pages, each with the SERVAL explorer:

| Page | Configuration | Compares |
|---|---|---|
| `docs/dev/` | `config/config_hefquin_dev.yaml` | development versions, typically the latest release, `main` and a feature branch |
| `docs/releases/` | `config/config_hefquin_releases.yaml` | releases only |

Run every command from the repository root.

## Requirements

- **Linux with Docker.** The scripts rely on Docker host networking.
- **Python 3.8 or later.**

## 1. Set up Python

Create a virtual environment, activate it and install the Python packages:

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install pyyaml matplotlib "snakemake>=6.8"
```

Activate the environment again in every new shell before running the benchmark:

```bash
source .venv/bin/activate
```

## 2. Prepare the images and the data

This is done once. Build the engine image, which provides the Java runtime for HeFQUIN, and pull the QLever image of
the endpoint:

```bash
python3 engines/build.py
python3 scripts/images.py
```

Download both datasets from Zenodo and build one QLever index for each (about 30 minutes):

```bash
snakemake -c1 download
snakemake -c1 index
```

## 3. Choose the versions

Each configuration file lists its versions in two places:

- the `hefquin:` section defines each version: a release or a branch
- `engines.list` selects the versions that run

For example, in `config/config_hefquin_dev.yaml`:

```yaml
engines:
  list:
    - hefquin-0.0.15
    - hefquin-main
    - hefquin-my-feature

hefquin:
  hefquin-0.0.15:
    release: "0.0.15"
  hefquin-main:
    branch: main
  hefquin-my-feature:
    branch: my-feature
```

The order of `engines.list` is the order of the runs.

Both configurations should write to the same output directory, so a version in both is run only once. A name must
therefore always mean the same version: never give a name used before to another release or branch.

`repetitions:` under each federation sets how many times each query is run. For `docs/dev/` this is typically 1, for
quick feedback. For `docs/releases/` it is more, for more reliable execution times.

## 4. Run the benchmark

```bash
scripts/run_hefquin.sh
```

The script handles the dev configuration first, then the releases configuration. For each, it:

1. copies the configuration to `config/config.yaml`
2. installs the HeFQUIN versions in `serval-data/hefquin/<name>/`
3. runs the benchmark on FedShop200, then on LargeRDFBench, starting and stopping each endpoint
4. builds the summary and writes the explorer to `docs/dev/` or `docs/releases/`

Runs already done are skipped, so only new versions run. When the script ends, even after a failure or Ctrl-C,
`config/config.yaml` is restored.

If the script is interrupted, run it again: it resumes where it stopped.

### Checking the progress

Each version writes one line per query to a log, in each federation and repetition. To follow the version that is
running, for example `hefquin-main` on FedShop200 in repetition 1:

```bash
tail -f output-2026-12/fedshop200/r1/runs-hefquin-main.log
```

Each line gives the query, its form, the version, its exit code (0: it ran without error) and its time.

To follow the progress of both configurations, in another shell, run:

```bash
python3 scripts/hefquin_progress.py
```

It shows a progress bar for each version in each federation and repetition, a total for each configuration, and a
bar for all runs left, with a rough estimate of the time left. It also shows the last run and marks the
configuration that is running. The bars refresh every 5 seconds. Press Ctrl-C to stop.

The exit codes it counts are not the outcome of the runs: a run that exits with 0 can still give wrong answers. The
outcomes are in the explorer.

Open `docs/dev/index.html` or `docs/releases/index.html` in a browser to see the results.

## Running a version again

The benchmark never runs a query again for a version that already has a run of it, even a failed one. To run a version
again, clear its runs:

```bash
python3 ./scripts/clear_engine_runs.py hefquin-main
```

This deletes the version's runs in every federation and repetition. Several versions can be given at once. Then run the
benchmark again (step 4).

## New commits on a branch

Each run of the benchmark (step 4) checks every installed branch against its latest commit on GitHub. When the branch
has a new commit, it is built again and its runs are cleared, so that it runs again. The old build and its results are
replaced. Releases never change, so they are never rebuilt.

The commit a branch was built from is in `serval-data/hefquin/<name>/COMMIT`.

## Removing an installed version

To rebuild a version by hand, delete its installation and clear its runs:

```bash
rm -rf serval-data/hefquin/hefquin-my-feature
python3 ./scripts/clear_engine_runs.py hefquin-my-feature
```

The next run of the benchmark (step 4) builds it again and runs it.
