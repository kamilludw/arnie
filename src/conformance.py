"""Pinned single-file corpus. Embedded in the driver at build time."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def corpus():
    entry = "IT'S SHOWTIME\n    "
    show = entry + "TALK TO THE HAND "
    yield "call", None, ("LEARN IT WELL twice(n: int) int\n    TAKE IT BACK n * 2\n\n"
                         + show + "twice(21)\n")
    yield "bad-type", None, entry + "STAY HERE x: int = NEGATIVE\n"
    yield "overflow", None, ("LEARN IT WELL inc(n: int) int\n    TAKE IT BACK n + 1\n\n"
                             + show + "inc(9223372036854775807)\n")
    yield "guard", None, """WHAT THE HELL ARE YOU Fault
    Empty

LEARN IT WELL read() (int, Fault?)
    TAKE IT BACK 42, NO CHANCE

IT'S SHOWTIME
    STAY HERE answer, err = read()
    WHAT IF THIS IS A DREAM err == NO CHANCE
        TALK TO THE HAND answer
    TALK TO THE HAND answer
"""
    yield "optional", None, entry + """STAY HERE x: int? = 42
    WHAT IF THIS IS A DREAM x != NO CHANCE
        TALK TO THE HAND x
"""
    yield "pure", None, """DO IT LEARN IT WELL log(n: int) void
    TALK TO THE HAND n
    TAKE IT BACK

LEARN IT WELL f() void
    log(3)
    TAKE IT BACK

""" + show + "1\n"
    yield "match", None, """WHAT THE HELL ARE YOU Flag
    Yes
    No

LEARN IT WELL test(x: Flag) int
    HOW DO I LOOK x
        Yes
            TAKE IT BACK 1

""" + show + "1\n"
    for seed in (17, 31, 41, 53):
        n = (seed * 73 + 19) % 101
        operand = "AFFIRMATIVE" if seed == 53 else str(seed)
        yield f"seed-{seed}", seed, show + f"({n}+{operand})*2\n"


def observe(exe, phase, path, reference):
    args = {"check": ["check", path, "--json"] if reference else ["typecheck", path],
            "fmt": ["fmt", path, "--stdout"], "run": ["run", path]}
    # Both observations must use the pinned corpus's original vocabulary.
    p = subprocess.run([exe, *args[phase]], capture_output=True, timeout=30,
                       env=dict(os.environ, ARNIE_NAMES="compat"))
    if p.returncode < 0 or p.returncode == 2 or p.returncode >= 128:
        raise ValueError(f"{exe} {phase} {path} failed ({p.returncode}): {p.stderr!r}")
    result = {"status": p.returncode, "stdout": p.stdout.decode(errors="surrogateescape"),
              "stderr": p.stderr.decode(errors="surrogateescape")}
    if phase == "check":
        if reference and p.stdout == b'{"version":2,"errors":[]}\n':
            result["stdout"] = ""
        if p.returncode == 1:
            try:
                error = json.loads(p.stderr)
                result["diagnostic"] = {k: error[k] for k in ("code", "start", "end")}
                result["stderr"] = ""
            except (KeyError, ValueError, TypeError):
                pass  # Compare malformed or non-JSON diagnostics verbatim.
    return result


def compare(left, right):
    failures = []
    cases = list(corpus())
    for name, seed, source in cases:
        path = Path(name + ".arn")
        for phase in ("check", "fmt", "run"):
            path.write_text(source)
            a = observe(left, phase, path, True)
            path.write_text(source)
            b = observe(right, phase, path, False)
            if a != b:
                diff = {k: [a.get(k), b.get(k)] for k in sorted(a.keys() | b.keys())
                        if a.get(k) != b.get(k)}
                failures.append(dict(case=name, seed=seed, source=source,
                                     phase=phase, differences=diff))
            if phase == "check" and a["status"]:
                break
    print(json.dumps(dict(cases=len(cases), divergences=failures)))
    return int(bool(failures))


def executable(arg):
    found = shutil.which(arg)
    if not found:
        raise ValueError(f"cannot execute {arg}")
    return Path(found).absolute()


try:
    reference = executable(sys.argv[1])
    candidate = executable(sys.argv[-1])
    with tempfile.TemporaryDirectory() as directory:
        os.chdir(directory)
        sys.exit(compare(reference, candidate))
except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
    print(f"conformance: {exc}", file=sys.stderr)
    sys.exit(2)
