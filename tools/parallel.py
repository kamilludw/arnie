"""Run ordinary unittest discovery in disjoint, independently copied trees."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

# Lanes start the longest nested builds together. New modules go to the
# ordinary lane. Only the two independent orchestration classes split.
def lane(name):
    module, _, method = name.rpartition(".")
    module = module.split(".")[0]
    if module == "test_history_replay":
        return "history" if method == "test_all" else "assembly"
    if module == "test_discovery_replay":
        return "two-tree" if method == "test_assembled_discovery" else "legacy"
    if module.startswith("test_rehearsal"):
        return "legacy"
    return "ordinary"


def account(expected, batches):
    actual = [item for batch in batches for item in batch]
    if not expected or len(set(expected)) != len(expected) or Counter(expected) != Counter(actual):
        raise ValueError(("discovery mismatch", Counter(expected) - Counter(actual),
                          Counter(actual) - Counter(expected)))


def flatten(suite):
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            yield from flatten(test)
        else:
            yield test.id()


def inventory():
    sys.path.insert(0, str(Path.cwd()))
    loader = unittest.TestLoader()
    ids = list(flatten(loader.discover("tests", "test_*.py")))
    if loader.errors:
        raise ValueError(loader.errors)
    groups = {}
    for name in ids:
        groups.setdefault(lane(name), []).append(name)
    if len(groups) == 1:
        # A smaller checkout can still isolate independent modules.
        groups = {}
        for name in ids:
            groups.setdefault(name.split(".")[0], []).append(name)
    account(ids, groups.values())
    return ids, groups


def inputs():
    for name in ("tools", "src", "tests", "examples", "docs", "seed", "showcase",
                 "milestones", ".github", "VERSION", "Makefile", "README.md",
                 "build/arnie", "build/bootstrap", "build/mixed", "build/independent",
                 "build/stage/scanner.c", "build/stage/driver.c", *Path("build").glob("*.inc")):
        base = Path(name)
        for file in base.rglob("*") if base.is_dir() else [base]:
            if file.is_file() and "__pycache__" not in file.parts and "_site" not in file.parts:
                yield file, hashlib.sha256(file.read_bytes()).digest()


def parse(data, expected):
    # The standard verbose runner prints one heading per test. Older Python
    # versions omit the method suffix in the parenthesized class name.
    rows = re.findall(r"^(\w+) \((\w+(?:\.\w+)+)\)(?= \.\.\.|$)", data, re.M)
    ids = [owner.removesuffix("." + method) + "." + method for method, owner in rows]
    count = re.search(r"^Ran (\d+) tests? in [^\n]+\n\nOK\n\Z", data, re.M)
    if not count or int(count[1]) != len(expected):
        raise ValueError("incomplete, skipped or unsuccessful discovery")
    account(expected, [ids])
    return ids


def execute(command, originals, name, tests):
    start = time.monotonic()
    with tempfile.TemporaryDirectory() as tmp:
        tree = Path(tmp)
        for source, digest in originals.items():
            target = tree / source
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
            if hashlib.sha256(target.read_bytes()).digest() != digest:
                raise ValueError(("input changed", source))
        flags = [flag for test in tests for flag in ("-k", test)]
        result = subprocess.run([*command, "-v", *flags], cwd=tree, capture_output=True)
    log = Path("build/discovery") / name
    log.with_suffix(".out").write_bytes(result.stdout)
    log.with_suffix(".err").write_bytes(result.stderr)
    try:
        result.check_returncode()
        ids = parse(result.stderr.decode(), tests)
    except Exception:
        sys.stdout.buffer.write(result.stdout)
        sys.stderr.buffer.write(result.stderr)
        raise
    print(f"{name} passed {len(ids)} tests in {time.monotonic()-start:.2f}s", file=sys.stderr, flush=True)
    return ids


def run(command):
    if command != ["python3", "-B", "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"]:
        raise ValueError("expected the complete unittest discovery command")
    start = time.monotonic()
    ids, groups = inventory()
    # -k uses substring matching. Verify the union before starting any worker.
    for tests in groups.values():
        account(tests, [[name for name in ids if any(key in name for key in tests)]])
    originals = dict(inputs())
    print(f"Preflight passed for {len(ids)} unique tests in {len(groups)} isolated trees", file=sys.stderr, flush=True)
    Path("build/discovery").mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=5) as pool:
        work = [pool.submit(execute, command, originals, name, tests) for name, tests in groups.items()]
        results = [task.result() for task in work]
    account(ids, results)
    if dict(inputs()) != originals:
        raise ValueError("discovery inputs changed")
    print(f"Ran {len(ids)} tests in {time.monotonic()-start:.3f}s\n\nOK", file=sys.stderr)


if __name__ == "__main__":
    run(sys.argv[1:])
