"""Check the cross-language workload report against a separate Python oracle."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "reference.json"
    subprocess.run([sys.executable, "tools/reference.py", sys.argv[1], path], check=True)
    report = json.loads(path.read_text())
    assert set(report["commands"]) == {"arnie", "c", "go"}
    assert set(report["inputs"]) == {"sales", "outage"}
    for name, chunks in report["inputs"].items():
        data = "".join(chunks)
        assert len(data) == 8192
        if name == "sales":
            expected = sum(map(int, (data[i:i+2] for i in range(0, len(data), 2))))
        else:
            expected = max(map(len, data.split("1")))
        for lang in report["commands"]:
            row = report["results"][name][lang]
            assert row["checksum"] == expected
            assert row["allocations"] >= 576
            assert len(row["samples_ns"]) == 9 and min(row["samples_ns"]) >= 0
