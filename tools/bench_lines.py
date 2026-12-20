"""Compare counting LF-terminated records via chunks and bounded lines."""
from pathlib import Path
from statistics import median
import subprocess
import sys
import tempfile
import time


program = """DO IT LEARN IT WELL COUNT() int
    STAY HERE R, OPEN = ioReader("in")
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK -1
    LIQUID METAL TOTAL = 0
    REPEAT
{read}
    WHAT IF THIS IS A DREAM ioClose(R) != NO CHANCE
        TAKE IT BACK -1
    TAKE IT BACK TOTAL

IT'S SHOWTIME
    TALK TO THE HAND COUNT()
"""
methods = {
    "chunks": """        STAY HERE DATA, ERR = ioReadChunk(R, 4096)
        WHAT IF THIS IS A DREAM ERR != NO CHANCE
            TAKE IT BACK -1
        WHAT IF THIS IS A DREAM bytes.length(DATA) == 0
            ABORT MISSION
        LIQUID METAL I = 0
        REPEAT I < bytes.length(DATA)
            WHAT IF THIS IS A DREAM bytes.at(DATA, I) == 10
                TOTAL += 1
            I += 1""",
    "lines": """        STAY HERE _, FOUND, ERR = ioReadLine(R, 65536)
        WHAT IF THIS IS A DREAM ERR != NO CHANCE
            TAKE IT BACK -1
        WHAT IF THIS IS A DREAM FOUND
            TOTAL += 1
        I GUESS NOT
            ABORT MISSION""",
}
with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    for name, read in methods.items():
        source = root / (name + ".arn")
        source.write_text(program.format(read=read))
        subprocess.run([sys.argv[1], "build", source, "-o", root / name], check=True)
    for label, data in [("short", b"abcdefg\n" * 8192), ("long", b"x" * 65535 + b"\n")]:
        (root / "in").write_bytes(data)
        expected = str(data.count(b"\n")).encode() + b"\n"
        samples = {name: [] for name in methods}
        for i in range(10):
            for name in (methods if i % 2 else reversed(methods)):
                start = time.perf_counter_ns()
                p = subprocess.run([root / name], cwd=d, capture_output=True, check=True, timeout=10)
                elapsed = (time.perf_counter_ns() - start) / 1e6
                assert p.stdout == expected and not p.stderr, p
                if i:
                    samples[name].append(elapsed)
        for name, times in samples.items():
            print(label, name, "median ms", median(times), times)
