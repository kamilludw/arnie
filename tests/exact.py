"""Exercise exact reads and bounded copies with short and stalled stdio."""
from pathlib import Path
import subprocess
import sys
import tempfile


def invoke(*args, error=None):
    p = subprocess.run([sys.argv[1], *args], text=True, capture_output=True, timeout=15)
    if error:
        assert p.returncode == 1 and error in p.stderr and not p.stdout, p
    else:
        assert p.returncode == 0 and not p.stderr, p
    return p.stdout


example = "examples/streams/exact.arn"
invoke("fmt", example, "--check")
assert invoke("run", example) == Path("tests/output/exact.txt").read_text()
with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    path = root / "test.arn"
    for call in ["_, _, _ = ioReadExact(0, 1)", "_, _ = ioCopy(0, 0, 1)"]:
        path.write_text("IT'S SHOWTIME\n    STAY HERE " + call + "\n")
        invoke("run", path)
    for statement, code in [
        ('STAY HERE _, _, _ = ioReadExact("bad", 1)', 'E010'),
        ('STAY HERE _, _ = ioCopy(1, 2, "bad")', 'E010'),
        ('STAY HERE _, _ = ioCopy(1, 2)', 'E021'),
        ('STAY HERE N, ERR = ioCopy(1, 2, 1)\n    TALK TO THE HAND N', 'E010'),
        ('STAY HERE _, OK, ERR = ioReadExact(1, 1)\n    TALK TO THE HAND OK', 'E010'),
    ]:
        path.write_text("IT'S SHOWTIME\n    " + statement + "\n")
        invoke("emit-c", path, error=code)
    path.write_text("""LEARN IT WELL PURE() int
    STAY HERE _, _ = ioCopy(1, 2, 3)
    TAKE IT BACK 1

IT'S SHOWTIME
    TALK TO THE HAND PURE()
""")
    invoke("check", path, error="E018")
    path.write_text("""DO IT LEARN IT WELL MARK(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

IT'S SHOWTIME
    STAY HERE R, A = ioReader("in")
    WHAT IF THIS IS A DREAM A == NO CHANCE
        STAY HERE W, B = ioWriter("out")
        WHAT IF THIS IS A DREAM B == NO CHANCE
            STAY HERE _, _, BIG = ioReadExact(R, 65537)
            WHAT IF THIS IS A DREAM BIG != NO CHANCE
                TALK TO THE HAND BIG == IoError.Argument
            STAY HERE _, BAD = ioCopy(R, W, -1)
            WHAT IF THIS IS A DREAM BAD != NO CHANCE
                TALK TO THE HAND BAD == IoError.Argument
            STAY HERE _, WRONG = ioCopy(W, R, 0)
            WHAT IF THIS IS A DREAM WRONG != NO CHANCE
                TALK TO THE HAND WRONG == IoError.Argument
            STAY HERE EMPTY, OK, ZERO = ioReadExact(MARK(R), MARK(0))
            WHAT IF THIS IS A DREAM ZERO == NO CHANCE
                TALK TO THE HAND OK
                TALK TO THE HAND bytes.length(EMPTY)
            STAY HERE Z, ISSUE = ioCopy(MARK(R), MARK(W), MARK(0))
            WHAT IF THIS IS A DREAM ISSUE == NO CHANCE
                TALK TO THE HAND Z
            STAY HERE DATA, FULL, ERR = ioReadExact(R, 65536)
            WHAT IF THIS IS A DREAM ERR == NO CHANCE
                TALK TO THE HAND FULL
                TALK TO THE HAND bytes.length(DATA)
            STAY HERE N, E = ioCopy(R, W, 65537)
            WHAT IF THIS IS A DREAM E == NO CHANCE
                TALK TO THE HAND N
            WHAT IF THIS IS A DREAM E != NO CHANCE
                TALK TO THE HAND E == IoError.Write
            STAY HERE X, RX = ioOffset(R)
            WHAT IF THIS IS A DREAM RX == NO CHANCE
                TALK TO THE HAND X
            STAY HERE Y, WY = ioOffset(W)
            WHAT IF THIS IS A DREAM WY == NO CHANCE
                TALK TO THE HAND Y
            STAY HERE _, _, SHORT = ioReadExact(R, 4)
            WHAT IF THIS IS A DREAM SHORT != NO CHANCE
                TALK TO THE HAND SHORT == IoError.Read
            STAY HERE TOTAL, LAST = ioOffset(R)
            WHAT IF THIS IS A DREAM LAST == NO CHANCE
                TALK TO THE HAND TOTAL
            STAY HERE _, FOUND, END = ioReadExact(R, 1)
            WHAT IF THIS IS A DREAM END == NO CHANCE
                TALK TO THE HAND FOUND
            TALK TO THE HAND ioClose(R) == NO CHANCE
            TALK TO THE HAND ioClose(W) == NO CHANCE
""")
    canonical = invoke("fmt", path, "--stdout")
    path.write_text(canonical)
    assert invoke("fmt", path, "--stdout") == canonical
    c = invoke("emit-c", path)
    prefix = """#include <stdio.h>
static size_t stall(const void *p,size_t n,size_t count,FILE *f) {
    static int calls;
    return calls++ || !count ? 0 : fwrite(p,n,1,f);
}
#define fwrite stall
"""
    yes, no = "AFFIRMATIVE", "NEGATIVE"
    head = [yes]*3 + ["1", "0", yes, "0", "1", "2", "0", "0", yes, "65536"]
    block = bytes(range(256))*256
    compiled = None
    for shim, tail, expected, written in [
        ("", block + b"!abc", ["65537", "131073", "65537", yes, "131076", no, yes, yes], block + b"!"),
        ("", b"abc", ["3", "65539", "3", "65539", no, yes, yes], b"abc"),
        (prefix, b"abc", [yes, "65539", "1", "65539", no, yes, no], b"a"),
    ]:
        if shim != compiled:
            compiled = shim
            subprocess.run(["cc", "-std=c17", "-O1", "-fsanitize=address,undefined",
                            "-fno-sanitize-recover=all", "-DARNIE_ARC_STATS", "-x", "c",
                            "-", "-o", root / "app"], input=shim+c, text=True, check=True)
        (root / "in").write_bytes(block+tail)
        p = subprocess.run(["./app"], cwd=root, capture_output=True, text=True, timeout=10)
        assert p.returncode == 0 and p.stdout.splitlines() == head + expected, p
        assert "live=0 live_bytes=0" in p.stderr, p
        assert (root / "out").read_bytes() == written
