"""Reject incomplete paired measurements or stale documentation."""
import json
import statistics
from pathlib import Path

docs = Path(__file__).resolve().parents[1] / "docs"
data = json.loads((docs / "library-results.json").read_text())
page = (docs / "libraries.md").read_text()
jobs = set()
for result in data["results"]:
    job = (result["op"], result["repetitions"])
    assert job not in jobs
    jobs.add(job)
    for engine in ["arnie", "node"]:
        times = result["samples"][engine]
        assert len(times) == 9 and min(times) > 0
        key = f'{job[0]}-{job[1]}-{engine}'
        assert f'data-sample="{key}">{statistics.median(times):.2f} ms<' in page, key
assert jobs == {(op, n) for op in ["parse", "compare", "satisfies", "escape"] for n in [1, 100000, 1000000]}
assert "libraries.html" in (docs / "index.md").read_text()
