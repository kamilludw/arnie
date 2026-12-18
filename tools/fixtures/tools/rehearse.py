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
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--candidate-plan", action="store_true", help="preflight a complete candidate checkout")
    mode.add_argument("--candidate", action="store_true", help="run make verify from the complete candidate root")
    mode.add_argument("--assembled-discovery", action="store_true", help="discover tests in both assembled grammars")
    mode.add_argument("--assemble", action="store_true", help="stage the complete corpus and replay history")
    mode.add_argument("--guide", action="store_true", help="preview or rehearse the guide text programs")
    parser.add_argument("--choices", type=Path, help="explicit guide review list")
    mode.add_argument("--discovery", action="store_true", help="inventory discovery and exercise the legacy cases")
    mode.add_argument("--history", action="store_true", help="run all unchanged milestones in a legacy environment")
    mode.add_argument("--offline", action="store_true", help="test an empty uppercase Makefile build and fallback")
    mode.add_argument("--roots", action="store_true", help="rebuild both uppercase roots and recover from C")
    args = parser.parse_args()
    if os.environ.get("ARNIE_DISCOVERY_REPLAY") == "1":
        parser.error("nested rehearsal inside discovery replay")
    with tempfile.TemporaryDirectory() as tmp:
        if args.candidate or args.candidate_plan:
            if not args.choices:
                parser.error("candidate rehearsal requires --choices")
            import candidate_checkout
            candidate_checkout.candidate(Path(tmp).resolve(), CHOICES, args.choices.resolve(), args.candidate)
            sys.exit(0)
        if args.assemble or args.assembled_discovery:
            if not args.choices:
                parser.error(("--assemble" if args.assemble else "--assembled-discovery") + " requires --choices")
            import offline
            offline.run(Path(tmp), CHOICES, history=args.assemble, discovery=args.assembled_discovery,
                        assembly=args.choices.resolve())
            sys.exit(0)
        if args.guide:
            import guide_rehearsal
            try:
                sys.exit(guide_rehearsal.run(Path(tmp), args.choices))
            except (ValueError, OSError, subprocess.CalledProcessError) as exc:
                parser.error(str(exc))
        if args.choices is not None:
            parser.error("--choices requires --guide")
        if args.offline or args.history or args.discovery:
            import offline
            offline.run(Path(tmp), CHOICES, history=args.history, discovery=args.discovery)
            sys.exit(0)
        if args.roots:
            with dual.linked(CHOICES, rehearsal=True) as (_, upper, hosts):
                roots(Path(tmp), upper, hosts)
            sys.exit(0)
        compiler = Path(tmp) / "arnie"
        dual.build(compiler, CHOICES, rehearsal=True)
        result = subprocess.run([sys.executable, "-I", "-B", dual.ROOT / "tests/rehearsal.py", compiler])
        sys.exit(result.returncode)
