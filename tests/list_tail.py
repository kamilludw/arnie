"""Native prefix assignment, snapshot semantics and string ownership."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from call_updates import exercise, run


def workload(n):
    program = f"""IT'S SHOWTIME
    LIQUID METAL XS: [string] = []
    REPEAT list.length(XS) < {n}
        XS = list.append(XS, string.concat("item", "!"))
    LIQUID METAL SUM = 0
    REPEAT list.length(XS) > 0
        WHAT IF THIS IS A DREAM XS[list.length(XS) - 1] == "item!"
            SUM += 1
        XS = XS[0..list.length(XS) - 1]
    TALK TO THE HAND SUM
    TALK TO THE HAND list.length(XS)
"""
    return program, f"{n}\n0\n".encode()


def measure(compiler, path, n, sanitize=False):
    source, expected = workload(n)
    path.write_text(source)
    run(compiler, "fmt", path, "--check")
    code = run(compiler, "emit-c", path)
    # Check that the preceding pop released its string by the next iteration.
    # This program creates exactly one dynamic string per element.
    probe, matches = re.subn(rb"(int64_t v\d+ = (v\d+)\.length;)",
                             rb"\1 if (arc_live != (size_t)\2.length) abort();", code)
    assert matches >= 4
    unit = path.with_suffix(".c")
    unit.write_bytes(probe)
    exe = path.with_suffix("")
    flags = ["-fsanitize=address,undefined", "-fno-sanitize-recover=all"] if sanitize else []
    run("cc", "-std=c17", "-DARNIE_LIST_STATS", "-DARNIE_ARC_STATS", *flags, unit, "-o", exe)
    p = subprocess.run([exe], capture_output=True, timeout=60)
    assert p.returncode == 0 and p.stdout == expected, p
    counts = re.fullmatch(rb"LIST copied_bytes=(\d+) capacity_changes=\d+\n"
                          rb"ARC allocations=(\d+) live=0 live_bytes=0 retains=(\d+) releases=(\d+)\n",
                          p.stderr)
    assert counts, p
    copied, allocations, retains, releases = map(int, counts.groups())
    assert allocations == n and releases == retains + n, p
    return code, expected, copied, releases


def checks(compiler, path):
    exercise(compiler, path, """LEARN IT WELL PRICES() [int]
    TAKE IT BACK [1, 2, 3]

DO IT LEARN IT WELL MARK(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

IT'S SHOWTIME
    LIQUID METAL A = PRICES()
    A = A[MARK(0)..MARK(2)]
    A = list.append(A, 4)
    TALK TO THE HAND A[2]
    TALK TO THE HAND PRICES()[2]
    A = A[1..3]
    TALK TO THE HAND A[0]
    A = A[0..0]
    A = A[0..0]
    TALK TO THE HAND list.length(A)
    LIQUID METAL XS = [string.concat("a", "!"), string.concat("b", "!"), string.concat("c", "!")]
    STAY HERE OLD = XS
    XS = XS[0..2]
    XS = list.append(XS, OLD[0])
    TALK TO THE HAND OLD[2]
    REPEAT ITEM in XS
        XS = XS[0..list.length(XS) - 1]
        TALK TO THE HAND ITEM
    TALK TO THE HAND list.length(XS)
    TALK TO THE HAND OLD[1]
""", b"0\n2\n4\n3\n2\n0\nc!\na!\nb!\na!\n0\nb!\n")

    # Discarding an extension leaves an initialized slot beyond XS.length.
    _, fallback = exercise(compiler, path, """IT'S SHOWTIME
    LIQUID METAL XS = [string.concat("a", "!"), string.concat("b", "!")]
    STAY HERE _ = list.append(XS, string.concat("hidden", "!"))
    XS = XS[0..1]
    XS = list.append(XS, string.concat("c", "!"))
    XS = list.append(XS[0..1], XS[1])
    TALK TO THE HAND XS[0]
    TALK TO THE HAND XS[1]
""", b"a!\nc!\n")

    assert fallback == 16, fallback

    exercise(compiler, path, """WHAT'S IN THIS JOB
    LABEL: string

IT'S SHOWTIME
    LIQUID METAL JOBS = [JOB(LABEL = string.concat("x", "!")), JOB(LABEL = string.concat("y", "!"))]
    STAY HERE LAST = JOBS[1]
    JOBS = JOBS[0..1]
    JOBS = JOBS[0..0]
    JOBS = list.append(JOBS, LAST)
    TALK TO THE HAND JOBS[0].LABEL
    TALK TO THE HAND list.length(JOBS)
""", b"y!\n1\n")

    prefix = "IT'S SHOWTIME\n    LIQUID METAL XS: [int] = []\n    XS = XS["
    for bounds in ("0..list.length(XS) - 1", "-1..0", "0..1"):
        path.write_text(prefix + bounds + "]\n")
        p = subprocess.run([compiler, "run", path], capture_output=True, timeout=60)
        assert p.returncode == 1 and b"list range out of bounds" in p.stderr and not p.stdout, p
    for bounds, error in [("0..NEGATIVE", b"E010"), ("0..", b"E004")]:
        path.write_text(prefix + bounds + "]\n")
        p = subprocess.run([compiler, "check", path], capture_output=True, timeout=60)
        assert p.returncode == 1 and error in p.stderr and not p.stdout, p

    # A shorter prefix can leave spare capacity even after reaching zero.
    _, truncated = exercise(compiler, path, """IT'S SHOWTIME
    LIQUID METAL XS = [string.concat("a", "!"), string.concat("b", "!"), string.concat("c", "!")]
    XS = XS[0..1]
    XS = list.append(XS, string.concat("d", "!"))
    TALK TO THE HAND XS[1]
    XS = XS[0..0]
    XS = list.append(XS, string.concat("e", "!"))
    TALK TO THE HAND XS[0]
""", b"d!\ne!\n")
    assert truncated == 0, truncated

    _, _, copied, releases = measure(compiler, path, 128, sanitize=True)
    assert (copied, releases) == (0, 256), (copied, releases)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        checks(Path(sys.argv[1]).resolve(), Path(folder) / "main.arn")
