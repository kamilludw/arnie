"""Concurrent benchmark tasks share counts. Check the IR path separately."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def measure(action, source):
    output = subprocess.check_output([sys.argv[1], action, source, "--json"])
    return json.loads(output)["benchmarks"]


with tempfile.TemporaryDirectory() as folder:
    source = Path(folder) / "parallel.arn"
    source.write_text("""LEARN IT WELL ALLOCATE(N: int) int
    LIQUID METAL SUM = 0
    REPEAT SUM < N
        SUM += string.length(string.concat("a", "b"))
    TAKE IT BACK SUM

LET'S KICK SOME ICE "tasks"
    HE HAD TO SPLIT
        STAY HERE A = ALLOCATE(1024)
        STAY HERE B = ALLOCATE(1024)
    TAKE IT BACK A + B
""")
    parallel, = measure("bench", source)
    assert parallel["checksum"] == 2048
    assert parallel["allocations"] == 1024 * 576, parallel

for action in sys.argv[2:]:
    sales, outage = measure(action, "examples/reference.arn")
    assert (sales["checksum"], outage["checksum"]) == (114, 4)
    assert sales["allocations"] == outage["allocations"] == 576
