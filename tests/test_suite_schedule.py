"""Exercise the Makefile's test scheduling with short stand-ins for the real commands."""
from pathlib import Path
import subprocess
import tempfile
import unittest


class Schedule(unittest.TestCase):
    def run_schedule(self, fail="none"):
        # Keep the dependency graph and recursive invocations. Stand in for selected
        # commands at both ends of each range, including the independent replay.
        points = {
            "tests/build_profiles.py build/arnie": "profiles",
            "0.99.26.sh": "recent",
            "examples/distribution/release_report.arn --check": "recent_done",
            "0.95.2.sh": "middle",
            "tests/navigation.py build/bootstrap": "middle_done",
            "0.76.2.sh": "older",
            "tests/callbacks.py build/bootstrap": "older_done",
            "tests/historical.py": "history",
            "tests/independent.py": "history_done",
        }
        makefile = Path("Makefile").read_text()
        recipes = makefile[makefile.index("test: build/arnie"):makefile.index(".PHONY: historical")]
        lines = ["build/arnie build/independent: ;"]
        for line in recipes.splitlines():
            if not line.startswith("\t") or line.startswith("\t$(MAKE)"):
                lines.append(line)
                continue
            for key, marker in list(points.items()):
                if key in line:
                    lines.append(f"\tpython3 probe.py {marker} {fail}")
                    del points[key]
        self.assertFalse(points)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "Makefile").write_text("\n".join(lines) + "\n")
            (root / "probe.py").write_text(PROBE)
            return subprocess.run(["make", "test"], cwd=root, capture_output=True, text=True, timeout=20)

    def test_concurrent_ranges(self):
        result = self.run_schedule()
        self.assertEqual(result.returncode, 0, result)
        self.assertEqual(result.stdout.count("completed range"), 4)
        self.assertNotIn("jobserver unavailable", result.stderr)

    def test_failed_recipe_stops_its_range_and_fails_test(self):
        result = self.run_schedule("middle")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("intentional failure", result.stderr)
        self.assertNotIn("completed range middle", result.stdout)


PROBE = '''
from pathlib import Path
import subprocess
import sys
import time

name, fail = sys.argv[1:]
if name.endswith("_done"):
    start = name[:-5]
    assert Path(start + ".ready").exists()
    print("completed range", start)
elif name == "profiles":
    Path("profiles").touch()
else:
    if name in ("middle", "history"):
        # The distribution and historical tests each launch make through Python.
        subprocess.run(["make", "build/arnie"], check=True)
    Path(name).touch()
    end = time.monotonic() + 5
    while not all(Path(n).exists() for n in ("recent", "middle", "older", "history")):
        assert time.monotonic() < end, "test ranges did not overlap"
        time.sleep(.01)
    assert Path("profiles").exists()
    if name == fail:
        sys.exit("intentional failure")
    Path(name + ".ready").touch()
'''
