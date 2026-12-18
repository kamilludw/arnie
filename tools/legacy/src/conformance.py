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
    yield from arithmetic(show)


def uppercase_corpus():
    entry = "IT'S SHOWTIME\n    "
    show = entry + "TALK TO THE HAND "
    yield "call", None, ("LEARN IT WELL TWICE(N: int) int\n    TAKE IT BACK N * 2\n\n"
                         + show + "TWICE(21)\n")
    yield "bad-type", None, entry + "STAY HERE X: int = NEGATIVE\n"
    yield "overflow", None, ("LEARN IT WELL INC(N: int) int\n    TAKE IT BACK N + 1\n\n"
                             + show + "INC(9223372036854775807)\n")
    yield "guard", None, """WHAT THE HELL ARE YOU FAULT
    EMPTY

LEARN IT WELL READ() (int, FAULT?)
    TAKE IT BACK 42, NO CHANCE

IT'S SHOWTIME
    STAY HERE ANSWER, ERR = READ()
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND ANSWER
    TALK TO THE HAND ANSWER
"""
    yield "optional", None, entry + """STAY HERE X: int? = 42
    WHAT IF THIS IS A DREAM X != NO CHANCE
        TALK TO THE HAND X
"""
    yield "pure", None, """DO IT LEARN IT WELL LOG(N: int) void
    TALK TO THE HAND N
    TAKE IT BACK

LEARN IT WELL F() void
    LOG(3)
    TAKE IT BACK

""" + show + "1\n"
    yield "match", None, """WHAT THE HELL ARE YOU FLAG
    YES
    NO

LEARN IT WELL TEST(X: FLAG) int
    HOW DO I LOOK X
        YES
            TAKE IT BACK 1

""" + show + "1\n"
    yield from arithmetic(show)
    yield "spelling", None, entry + "STAY HERE oldName = 42\n    TALK TO THE HAND oldName\n"


def arithmetic(show):
    for seed in (17, 31, 41, 53):
        n = (seed * 73 + 19) % 101
        operand = "AFFIRMATIVE" if seed == 53 else str(seed)
        yield f"seed-{seed}", seed, show + f"({n}+{operand})*2\n"


def observe(command, phase, path, reference):
    args = {"check": ["check", path, "--json"] if reference else ["typecheck", path],
            "fmt": ["fmt", path, "--stdout"], "run": ["run", path]}
    p = subprocess.run([*command, *args[phase]], capture_output=True, timeout=30)
    if p.returncode < 0 or p.returncode == 2 or p.returncode >= 128:
        raise ValueError(f"{command[0]} {phase} {path} failed ({p.returncode}): {p.stderr!r}")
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


def compare(left, right, cases):
    failures = []
    cases = list(cases)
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
    args = sys.argv[1:]
    selector = []
    cases = corpus
    if args and args[0] in ("--names=uppercase", "--names=legacy", "--corpus=uppercase"):
        option = args.pop(0)
        if option != "--names=legacy":
            cases = uppercase_corpus
        if option.startswith("--names="):
            selector = [option]
    candidate_selector = []
    if selector and len(args) >= 2 and args[1].startswith("--candidate-names="):
        choice = args.pop(1).split("=", 1)[1]
        if choice not in ("uppercase", "legacy") or len(args) != 2:
            raise ValueError("expected --candidate-names=uppercase|legacy COMPILER")
        candidate_selector = ["--names=" + choice]
    if len(args) not in (1, 2):
        raise ValueError("expected a compiler and optional external candidate")
    reference = [executable(args[0]), *selector]
    candidate = reference if len(args) == 1 else [executable(args[1]), *candidate_selector]
    with tempfile.TemporaryDirectory() as directory:
        os.chdir(directory)
        sys.exit(compare(reference, candidate, cases()))
except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
    print(f"conformance: {exc}", file=sys.stderr)
    sys.exit(2)
