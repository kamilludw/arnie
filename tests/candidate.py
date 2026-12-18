"""Run outside discovery so the candidate can execute the entire outer suite."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

from discovery_replay import cases
from rehearsal import snapshot

if __name__ == "__main__":
    roots = [Path(name) for name in ("src", "seed", "showcase", "tests", "docs", "tools")]
    before = [snapshot(root) for root in roots]
    sys.path.insert(0, str(Path.cwd()))
    loader = unittest.TestLoader()
    ids = sorted(test.id() for test in cases(loader.discover("tests", "test_*.py")))
    assert not loader.errors, loader.errors
    assert len(set(ids)) == len(ids) >= 308
    mode = "--candidate-plan" if sys.argv[1:] == ["--plan"] else "--candidate"
    result = subprocess.run([sys.executable, "-B", "tools/rehearse.py", mode, "--choices", "tools/guide-choices.json"],
                            stdout=subprocess.PIPE, timeout=5400)
    assert result.returncode == 0, ("candidate verification", result.returncode)
    assert before == [snapshot(root) for root in roots]
    report = json.loads(result.stdout)
    assert report["inventory"] == ids
    assert report["version"] == Path("VERSION").read_text().strip()
    assert report["showcase"] == {str(name): value.hex() for name, value in before[2].items()}
    assert report["assembly"]["examples"]["uppercase_runs"] >= 109
    assert report["assembly"]["guide"]["uppercase_runs"] == 87
    assert report["grammar"] == "uppercase" and report["compatibility"] == "legacy"
    assert report["seed_checks"] == 2 and report["cache_isolated"]
    if mode == "--candidate":
        assert report["root_command"] == ["make", "verify"]
        assert report["outer"] == len(ids)
        assert report["legacy_commands"] >= 89
        assert report["assembled"] >= 32
        assert report["fallback"] and report["regression"]
    print(json.dumps(report, sort_keys=True))
