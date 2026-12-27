"""Compare native builds of literal integer lists on two compilers."""
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
import tempfile
from time import perf_counter_ns


def run(*command):
    result = subprocess.run(command, capture_output=True, timeout=120)
    if result.returncode or result.stderr:
        raise RuntimeError(result)
    return result.stdout


def measure(folder, count, compilers):
    path = folder / "main.arn"
    exe = folder / "app"
    values = list(range(count))
    path.write_text("IT'S SHOWTIME\n    STAY HERE XS = [" + ", ".join(map(str, values))
                    + "]\n    REPEAT X in XS\n        TALK TO THE HAND X\n")
    expected = b"".join(f"{x}\n".encode() for x in values)
    results = {}
    for name, compiler in compilers:
        c = run(compiler, "emit-c", path)
        if not c or c != run(compiler, "emit-c", path):
            raise RuntimeError(f"unstable C for {name}")
        calls = c.count(b" = list_append(v")
        if calls != (count if name == "baseline" else 0):
            raise RuntimeError(f"{name} emitted {calls} appends for {count} elements")
        results[name] = {"c_bytes": len(c), "appends": calls, "samples_ms": []}
    for pair in range(10):
        for name, compiler in compilers[::1 if pair % 2 else -1]:
            exe.unlink(missing_ok=True)
            start = perf_counter_ns()
            out = run(compiler, "build", path, "-o", exe)
            elapsed = (perf_counter_ns() - start) / 1e6
            if out or run(exe) != expected:
                raise RuntimeError(f"unexpected output from {name} at {count}")
            if pair:
                results[name]["samples_ms"].append(elapsed)
    for row in results.values():
        samples = row["samples_ms"]
        row["median_ms"] = median(samples)
        row["mad_ms"] = median(abs(x - median(samples)) for x in samples)
    return {"items": count, "source_bytes": path.stat().st_size, **results}


if __name__ == "__main__":
    baseline, candidate = map(Path, sys.argv[1:])
    drivers = [("baseline", baseline.resolve()), ("candidate", candidate.resolve())]
    with tempfile.TemporaryDirectory() as directory:
        print(json.dumps([measure(Path(directory), n, drivers) for n in (64, 512, 2048)], indent=2))
