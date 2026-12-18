"""Exercise the actual default and both clean-build compiler families."""
import argparse
import json
from pathlib import Path
import subprocess
import re

from uppercase_cache import check_pair
import unittest


def run(*args, status=0):
    result = subprocess.run(args, capture_output=True, timeout=120)
    assert result.returncode == status, (args, result.returncode, result.stderr[:500])
    assert not (result.stdout if status else result.stderr), (args, result.stdout[:300], result.stderr[:300])
    return result.stderr if status else result.stdout


def check(complete, sanitized):
    upper = Path("tools/target/namemode.arn")
    old = Path("tools/fixtures/examples/namemode.arn")
    assert run("build/arnie", "run", "tools/target/read_id.arn") == b"42\n"
    assert Path("examples/namemode.arn").read_bytes() == upper.read_bytes()
    version = Path("VERSION").read_bytes()
    heading = re.search(rb"^## (\d+\.\d+\.\d+) ", Path("docs/history.md").read_bytes(), re.M)
    assert heading and version == heading[1] + b"\n"
    run("python3", "-B", "tools/release.py")
    for command in ([], ["--names=uppercase"], ["--names=legacy"]):
        good, bad = (old, upper) if command == ["--names=legacy"] else (upper, old)
        assert run("build/arnie", *command, "run", good) == b"items 42\n"
        assert b"E004" in run("build/arnie", *command, "check", bad, status=1)
    check_pair(unittest.TestCase(), ["build/arnie", "--names=legacy"], ["build/arnie"],
               peer=["build/arnie", "--names=uppercase"])
    if not complete:
        return

    compat = Path("build/compatibility")
    assert (compat / "examples/namemode.arn").read_bytes() == old.read_bytes()
    assert (compat / "tests/milestones/0.24.0.sh").read_bytes() == Path("tests/milestones/0.24.0.sh").read_bytes()
    for base, good, bad, count in [(Path("."), upper, old, 12), (compat, old, upper, 11)]:
        for name in ("arnie", "mixed", "independent", "bootstrap"):
            app = base / "build" / name
            assert run(app, "run", good) == b"items 42\n", app
            assert b"E004" in run(app, "check", bad, status=1), app
            if name != "bootstrap":
                assert json.loads(run(app, "conformance")) == dict(cases=count, divergences=[]), app
            if sanitized:
                symbols = run("nm", app)
                assert b"__asan_" in symbols and b"__ubsan_" in symbols, app
        for unit in ("scanner", "driver"):
            assert (base / "build/stage" / (unit + ".c")).read_bytes() == (base / "seed" / (unit + ".c")).read_bytes()
    assert run("build/mixed", "--names=legacy", "run", old) == b"items 42\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--complete", action="store_true")
    parser.add_argument("--sanitized", action="store_true")
    args = parser.parse_args()
    check(args.complete, args.sanitized)
