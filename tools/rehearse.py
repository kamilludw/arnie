"""Test uppercase as the default in a temporary link and disposable example trees."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import dual
import reviewed_seed
import target_snapshot as snapshot

ROOT = dual.ROOT
CHOICES = ROOT / "tools/target/scanner-names.json"


def compile_stage(directory, seeds, previous, hosts):
    directory.mkdir()
    compiler = directory / "arnie"
    bundle = directory / "roots.c"
    if previous is not None:
        bundle.write_bytes(previous)
    objects = []
    for unit, entry, flags in (("scanner", "arnie_tokens", ["-DARNIE_SCANNER"]),
                               ("driver", "arnie_driver", ["-include", ROOT / "src/native.h"])):
        source = seeds / (unit + ".c") if previous is None else bundle
        obj = directory / (unit + ".o")
        subprocess.run(["cc", "-std=c17", *flags, "-Dmain=" + entry, "-c", source, "-o", obj],
                       check=True)
        objects.append(obj)
    subprocess.run(["cc", "-std=c17", "-DARNIE_REHEARSAL", ROOT / "tools/target/dual.c",
                    *objects, *hosts, "-o", compiler], check=True)
    return compiler


def roots(work, upper, hosts):
    tree = work / "checkout"
    tree.mkdir()
    src, seeds = tree / "src", tree / "seed"
    snapshot.write_new(src, snapshot.inventory(upper, snapshot.review()["sources"]))
    snapshot.verify(src)
    hashes = reviewed_seed.HASHES
    snapshot.write_new(seeds, snapshot.inventory(upper, hashes))
    script = "milestones/0.24.0.sh"
    snapshot.write_new(tree / "tests", {script: (ROOT / "tests" / script).read_bytes()})

    def check(compiler, *flags):
        data = subprocess.check_output([sys.executable, "-I", "-B", ROOT / "tests/rehearsal_roots.py",
                                        compiler, *flags], cwd=tree)
        snapshot.verify(src)
        snapshot.inventory(seeds, hashes, exact=True)
        return data

    previous = None
    for stage in range(1, 4):
        compiler = compile_stage(work / str(stage), seeds, previous, hosts)
        rebuilt = check(compiler, "--controls") if stage == 1 else check(compiler)
        if previous is not None and previous != rebuilt:
            raise ValueError(f"stage {stage} changed the rebuilt roots")
        previous = rebuilt

    # Recover from the pinned C kit and the source snapshot alone.
    recovered = work / "recovered"
    seeds.rename(work / "reference")
    snapshot.recover_verified(src, recovered)
    (work / "reference").rename(seeds)
    if check(recovered) != previous:
        raise ValueError("recovery changed the rebuilt roots")
    print(json.dumps(dict(stages=3, recovered=True, regression_runs=4, seed_tampers=2,
                          source_tampers=2, bundle_sha256=hashlib.sha256(previous).hexdigest())))


if __name__ == "__main__":
    if os.environ.get("ARNIE_DISCOVERY_REPLAY") == "1":
        argparse.ArgumentParser().error("nested rehearsal inside discovery replay")
    from compatibility import historical
    historical(__file__)
