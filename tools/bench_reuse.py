"""Compare v0.99.45 and candidate runtime on hot native list returns."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from bench import run, stats
from bench_literals import run as capture


CALLS = 300000
PROBE = b"""#include <stdlib.h>
static size_t calls, live;
static void *allocate(size_t n) { ++calls; ++live; return malloc(n); }
static void *grow(void *p, size_t n) { ++calls; if (!p) ++live; return realloc(p,n); }
static void dispose(void *p) { if (p) --live; free(p); }
#define malloc allocate
#define realloc grow
#define free dispose
#define main generated_main
"""
REPORT = b"""
#undef main
int main(void) {
    int status = generated_main();
    printf("%zu\\n", calls);
    return status || live != 0;
}
"""


def measure(folder, drivers, kind, values):
    path = folder / "main.arn"
    path.write_text(f"""LEARN IT WELL VALUES() [{kind}]
    TAKE IT BACK [{', '.join(values)}]

IT'S SHOWTIME
    LIQUID METAL TOTAL = 0
    LIQUID METAL I = 0
    REPEAT I < {CALLS}
        STAY HERE XS = VALUES()
        WHAT IF THIS IS A DREAM XS[I % 3] == {values[1]}
            TOTAL += 1
        I += 1
    TALK TO THE HAND TOTAL
""")
    expected = f"{CALLS // 3}\n".encode()
    results = {"type": kind, "calls": CALLS}
    samples = {}
    for label, compiler in drivers:
        code = capture(compiler, "emit-c", path)
        if not code or code != capture(compiler, "emit-c", path):
            raise RuntimeError(f"unstable C for {label}")
        unit = folder / "probe.c"
        probe = folder / "probe"
        unit.write_bytes(PROBE + code + REPORT)
        capture("cc", "-std=c17", unit, "-o", probe)
        allocations = 3 * CALLS if label == "baseline" else 0
        run([probe], expected + f"{allocations}\n".encode())
        unit.write_bytes(code)
        capture("cc", "-std=c17", "-O2", unit, "-o", folder / label)
        results[label] = {"allocations": allocations, "c_bytes": len(code)}
        samples[label] = []
    for pair in range(10):
        for label, _ in drivers[::1 if pair % 2 else -1]:
            elapsed = run([folder / label], expected)
            if pair:
                samples[label].append(elapsed)
    for label, times in samples.items():
        results[label].update(stats(times))
    return results


if __name__ == "__main__":
    baseline, candidate = map(Path, sys.argv[1:])
    drivers = [("baseline", baseline.resolve()), ("candidate", candidate.resolve())]
    with tempfile.TemporaryDirectory() as folder:
        cases = [("int", ["-4", "5", "7"]), ("float", ["-0.5", "1.25", "2.5"]),
                 ("bool", ["NEGATIVE", "AFFIRMATIVE", "NEGATIVE"])]
        print(json.dumps([measure(Path(folder), drivers, *case) for case in cases], indent=2))
