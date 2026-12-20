"""Native property selection, generation, shrinking and diagnostics."""
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()


def run(name, seed, status, source, *extra):
    file.write_text(source)
    result = subprocess.run([compiler, "test", file, "--property", name, "--seed", str(seed), *extra],
                            text=True, capture_output=True, timeout=30)
    assert result.returncode == status, result
    if status == 0:
        assert not result.stderr, result
    return result


def predicate(body):
    return f"LEARN IT WELL SQUARE(N: int) bool\n    TAKE IT BACK {body}\n"


with tempfile.TemporaryDirectory() as directory:
    file = Path(directory) / "test.arn"
    good = predicate("N * N >= 0")
    for seed in (42, 0, 2**63 - 1, -(2**63)):
        result = run("SQUARE", seed, 0, good)
        assert result.stdout == f"PASS SQUARE seed={seed} trials=100\n"
    for seed in ("", " 1", "+1", "2a", "-", 2**63, -(2**63)-1):
        assert "seed" in run("SQUARE", seed, 2, good).stderr
    assert "usage:" in run("SQUARE", 1, 2, good, "--json").stderr
    assert "unknown property" in run("ABSENT", 42, 1, good).stderr
    for bad in ("LEARN IT WELL SQUARE(N: int) int\n    TAKE IT BACK N\n",
                "LEARN IT WELL SQUARE(N: bool) bool\n    TAKE IT BACK N\n",
                "DO IT LEARN IT WELL SQUARE(N: int) bool\n    TALK TO THE HAND N\n    TAKE IT BACK N > 1\n"):
        assert "pure (int) => bool" in run("SQUARE", 42, 1, bad).stderr
    assert "fixture=SQUARE(0)" in run("SQUARE", 42, 1, predicate("N != 0")).stdout
    assert "fixture=SQUARE(-7)" in run("SQUARE", 42, 1, predicate("N > -7")).stdout
    trap = run("SQUARE", 42, 1, predicate("1 / N >= 0"))
    assert "division by zero" in trap.stdout and "fixture=SQUARE(0)" in trap.stdout
    assert "fixture=SQUARE(1)" in run("SQUARE", 42, 1, predicate("1 / N > 1")).stdout
    invalid = good + '\nCOME OVER AND FIND OUT "bad"\n    NO FEAR 1\n'
    assert "bool" in run("SQUARE", 42, 1, invalid).stderr
    # The most recent successful operation is not the predicate's failure site.
    branch = """LEARN IT WELL BRANCH(N: int) bool
    WHAT IF THIS IS A DREAM N > 50
        TAKE IT BACK N * N < 100
    TAKE IT BACK N + 0 < 10
"""
    assert "fixture=BRANCH(10)" in run("BRANCH", 42, 1, branch).stdout
