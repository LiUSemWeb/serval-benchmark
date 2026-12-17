#!/usr/bin/env python3
"""
Install the HeFQUIN versions defined in the "hefquin" section of config/config.yaml.

Each version is a GitHub release or a branch built at its latest commit,
and will be installed in serval-data/hefquin/<name>/. Installed versions
are skipped.

To rebuild a version, delete it from its directory:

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


def main():
    for name, v in CONFIG["hefquin"].items():
        target = path("data") / "hefquin" / name
        shown = target.relative_to(ROOT)
        if target.exists():
            step(f"{name}: already in {shown}")
            continue
        with tempfile.TemporaryDirectory() as tmp:
            built = release(v["release"], Path(tmp)) if "release" in v else branch(v["branch"], Path(tmp))
            target.parent.mkdir(exist_ok=True)
            shutil.move(str(built), str(target))
        step(f"{name}: installed in {shown}")


if __name__ == "__main__":
    main()
