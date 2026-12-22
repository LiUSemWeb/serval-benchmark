#!/usr/bin/env python3
"""
Install the HeFQUIN versions defined in the "hefquin" section of config/config.yaml.

Each version is a GitHub release or a branch built at its latest commit,
and will be installed in serval-data/hefquin/<name>/. Installed releases
are skipped.

An installed branch is rebuilt when GitHub has a newer commit than the
one it was built from, and its runs are cleared so that it runs again
(scripts/clear_engine_runs.py).

To rebuild a version by hand, delete it from its directory:

    rm -rf serval-data/hefquin/hefquin-0.0.15  # a release
    rm -rf serval-data/hefquin/hefquin-main    # a branch

Usage: python3 engines/hefquin.py
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from common import CONFIG, ROOT, path, run, step

URL = "https://github.com/LiUSemWeb/HeFQUIN"


def release(version, tmp):
    run(["curl", "-fL", "-o", str(tmp / "h.zip"), f"{URL}/releases/download/{version}/HeFQUIN-{version}.zip"])
    run(["unzip", "-q", str(tmp / "h.zip"), "-d", str(tmp)])
    return tmp / f"HeFQUIN-{version}"


def branch(name, tmp):
    src, out = tmp / "src", tmp / "out"
    run(["git", "clone", "--branch", name, URL, str(src)])
    run(["docker", "run", "--rm", "-v", f"{src}:/src", "-w", "/src", "maven:3-eclipse-temurin-17", "sh", "-c",
         f"mvn -q -DskipTests -Dmaven.javadoc.skip=true package && (chown -R {os.getuid()}:{os.getgid()} /src 2>/dev/null || true)"])
    shutil.copytree(src / "bin", out / "bin")
    (out / "libs").mkdir()
    for jar in (src / "hefquin-cli" / "target").glob("hefquin-cli-*.jar"):
        shutil.copy2(jar, out / "libs")
    (out / "COMMIT").write_text(subprocess.check_output(["git", "-C", str(src), "rev-parse", "HEAD"], text=True))
    return out


def latest_commit(name):
    """The latest commit of a branch on GitHub, or None if unknown."""
    out = subprocess.run(["git", "ls-remote", URL, f"refs/heads/{name}"], capture_output=True, text=True)
    return out.stdout.split()[0] if out.returncode == 0 and out.stdout.strip() else None


def main():
    for name, v in CONFIG["hefquin"].items():
        target = path("data") / "hefquin" / name
        shown = target.relative_to(ROOT)
        rebuild = False
        if target.exists():
            if "release" in v:
                step(f"{name}: already in {shown}")
                continue
            # A branch is rebuilt when it has a new commit. If GitHub
            # cannot be reached, the installed build is kept.
            commit = target / "COMMIT"
            installed = commit.read_text().strip() if commit.exists() else None
            latest = latest_commit(v["branch"])
            if latest is None or latest == installed:
                step(f"{name}: already in {shown}, at the latest commit of {v['branch']}"
                     if latest else f"{name}: already in {shown} (latest commit of {v['branch']} unknown)")
                continue
            step(f"{name}: new commit on {v['branch']}: {(installed or '?')[:7]} -> {latest[:7]}")
            rebuild = True
        with tempfile.TemporaryDirectory() as tmp:
            built = release(v["release"], Path(tmp)) if "release" in v else branch(v["branch"], Path(tmp))
            # The old build is removed only once the new one is built
            if target.exists():
                shutil.rmtree(target)
            target.parent.mkdir(exist_ok=True)
            shutil.move(str(built), str(target))
        step(f"{name}: installed in {shown}")
        if rebuild:
            # The runs of the old build would be skipped by the
            # benchmark, so the new build would never run
            run([sys.executable, str(ROOT / "scripts" / "clear_engine_runs.py"), name])


if __name__ == "__main__":
    main()
