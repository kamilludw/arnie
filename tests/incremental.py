"""Inspect literal Make dependencies even on case-insensitive volumes."""
import os
from pathlib import Path
import subprocess
import time


def make(tree, *options):
    return subprocess.check_output(["make", *options, "build/arnie"], cwd=tree, text=True)


def graph(tree, names):
    database = make(tree, "-np").splitlines()
    for target in ("build/arnie", "build/mixed", "build/scanner"):
        rule, = [line for line in database if line.startswith(target + ": ")]
        actual = sorted(path for path in rule.split() if path.endswith(".arn"))
        expected = sorted(set(names) - ({"src/driver.arn"} if target == "build/scanner" else set()))
        if actual != expected:
            raise ValueError((target, actual, expected))


def check(tree, names):
    graph(tree, names)
    sources = {name: (tree / name).read_bytes() for name in names}
    compiler = tree / "build/arnie"
    stage = [tree / "build/stage" / unit for unit in ("driver.c", "scanner.c")]
    stamps = [p.stat().st_mtime_ns for p in [compiler, *stage]]

    def pending():
        return "python3 tools/seed.py build/seed build/stage" in make(tree, "-n").splitlines()

    if pending():
        raise ValueError("unexpected clean rebuild")
    # A wildcard alone would drop a deleted dependency from Make's database.
    for name in names:
        if name.count("/") != 2:
            continue
        path = tree / name
        hidden = path.with_suffix(".missing")
        path.rename(hidden)
        try:
            result = subprocess.run(["make", "-n", "build/arnie"], cwd=tree, capture_output=True)
            if result.returncode != 2 or name.encode() not in result.stderr:
                raise ValueError(("missing dependency accepted", name, result.stderr))
        finally:
            hidden.rename(path)
    # Older versions of Make compare whole seconds. Never future-date inputs.
    time.sleep(max(0, int(compiler.stat().st_mtime) + 1 - time.time()))
    for name in names:
        path = tree / name
        before = path.stat()
        try:
            path.touch()
            if not pending():
                raise ValueError(("missed change", name))
        finally:
            os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
        if pending():
            raise ValueError(("still stale", name))
    (tree / next(n for n in names if n.endswith("/checker.arn"))).touch()
    make(tree, "-s")
    if pending() or any(p.stat().st_mtime_ns <= old for p, old in zip([compiler, *stage], stamps)):
        raise ValueError("incremental rebuild failed")
    for path in stage:
        if path.read_bytes() != (tree / "seed" / path.name).read_bytes():
            raise ValueError(("changed translation", path))
    if sources != {name: (tree / name).read_bytes() for name in names}:
        raise ValueError("incremental build changed a source")
