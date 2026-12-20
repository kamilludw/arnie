"""Exercise bounded native transfers, checked progress and explicit completion."""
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


example = "examples/streams/progress.arn"
invoke("fmt", example, "--check")
assert invoke("run", example) == Path("tests/output/progress.txt").read_text()
with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    path = root / "test.arn"
    for statement, code in [
        ('STAY HERE _, _ = ioReadSome("bad", 1)', 'E010'),
        ('STAY HERE _, _ = ioWriteSome(1, "bad")', 'E010'),
        ('STAY HERE _, _ = ioOffset()', 'E021'),
        ('STAY HERE _, _ = ioOffset(1, )', 'E021'),
        ('STAY HERE N, _ = ioWriteSome(1, bytes.encode("x"))', 'E020'),
        ('STAY HERE N, ERR = ioOffset(1)\n    TALK TO THE HAND N', 'E010'),
    ]:
        path.write_text("IT'S SHOWTIME\n    " + statement + "\n")
        invoke("emit-c", path, error=code)
    path.write_text("""LEARN IT WELL PURE() int
    STAY HERE _, _ = ioOffset(0)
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
        STAY HERE _, BAD = ioReadSome(R, 65537)
        WHAT IF THIS IS A DREAM BAD != NO CHANCE
            TALK TO THE HAND BAD == IoError.Argument
        STAY HERE _, WRONG = ioWriteSome(R, bytes.encode(""))
        WHAT IF THIS IS A DREAM WRONG != NO CHANCE
            TALK TO THE HAND WRONG == IoError.Argument
        STAY HERE EMPTY, ZERO = ioReadSome(MARK(R), MARK(0))
        WHAT IF THIS IS A DREAM ZERO == NO CHANCE
            TALK TO THE HAND bytes.length(EMPTY)
        STAY HERE DATA, ERR = ioReadSome(R, 65536)
        WHAT IF THIS IS A DREAM ERR == NO CHANCE
            TALK TO THE HAND bytes.length(DATA)
        STAY HERE LAST, END = ioReadChunk(R, 5)
        WHAT IF THIS IS A DREAM END == NO CHANCE
            TALK TO THE HAND bytes.length(LAST)
        STAY HERE TOTAL, ISSUE = ioOffset(R)
        WHAT IF THIS IS A DREAM ISSUE == NO CHANCE
            TALK TO THE HAND TOTAL
        TALK TO THE HAND ioClose(R) == NO CHANCE
        STAY HERE _, CLOSED = ioOffset(R)
        WHAT IF THIS IS A DREAM CLOSED != NO CHANCE
            TALK TO THE HAND CLOSED == IoError.Argument
    STAY HERE RECORD, READ = ioRead("in")
    WHAT IF THIS IS A DREAM READ == NO CHANCE
        STAY HERE W, B = ioWriter("out")
        WHAT IF THIS IS A DREAM B == NO CHANCE
            STAY HERE N, FIRST = ioWriteSome(W, RECORD)
            WHAT IF THIS IS A DREAM FIRST == NO CHANCE
                TALK TO THE HAND N
                STAY HERE M, SECOND = ioWriteSome(W, bytes.slice(RECORD, N, bytes.length(RECORD)))
                WHAT IF THIS IS A DREAM SECOND == NO CHANCE
                    TALK TO THE HAND M
            STAY HERE POS, FAIL = ioOffset(W)
            WHAT IF THIS IS A DREAM FAIL == NO CHANCE
                TALK TO THE HAND POS
            TALK TO THE HAND ioClose(W) == NO CHANCE
""")
    canonical = invoke("fmt", path, "--stdout")
    path.write_text(canonical)
    assert invoke("fmt", path, "--stdout") == canonical
    c = invoke("emit-c", path)
    subprocess.run(["cc", "-std=c17", "-O1", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", "-DARNIE_ARC_STATS", "-x", "c",
                    "-", "-o", root / "prog"], input=c, text=True, check=True)
    data = bytes(range(256)) * 256 + b"!"
    (root / "in").write_bytes(data)
    p = subprocess.run(["./prog"], cwd=root, capture_output=True, text=True, timeout=10)
    yes = "AFFIRMATIVE"
    assert p.returncode == 0 and p.stdout.splitlines() == [
        yes, yes, "1", "0", "0", "65536", "1", "65537", yes, yes,
        "65536", "1", "65537", yes], p
    assert "live=0 live_bytes=0" in p.stderr, p
    assert (root / "out").read_bytes() == data

    # Simulate exhaustion without transferring exabytes.
    path.write_text("""IT'S SHOWTIME
    STAY HERE R, A = ioReader("in")
    WHAT IF THIS IS A DREAM A == NO CHANCE
        STAY HERE _, BAD = ioReadSome(R, 1)
        WHAT IF THIS IS A DREAM BAD != NO CHANCE
            TALK TO THE HAND BAD == IoError.Read
        STAY HERE X, RX = ioOffset(R)
        WHAT IF THIS IS A DREAM RX == NO CHANCE
            TALK TO THE HAND X
        STAY HERE DONE = ioClose(R)
        WHAT IF THIS IS A DREAM DONE != NO CHANCE
            TALK TO THE HAND DONE == IoError.Read
    STAY HERE W, B = ioWriter("out")
    WHAT IF THIS IS A DREAM B == NO CHANCE
        STAY HERE _, FAIL = ioWriteSome(W, bytes.encode("x"))
        WHAT IF THIS IS A DREAM FAIL != NO CHANCE
            TALK TO THE HAND FAIL == IoError.Write
        STAY HERE Y, WY = ioOffset(W)
        WHAT IF THIS IS A DREAM WY == NO CHANCE
            TALK TO THE HAND Y
        STAY HERE FINISH = ioClose(W)
        WHAT IF THIS IS A DREAM FINISH != NO CHANCE
            TALK TO THE HAND FINISH == IoError.Write
""")
    c = invoke("emit-c", path).replace("streams = s;", "streams = s; s->offset = INT64_MAX;")
    c = c.replace("int failed = fclose(s->file)", "if (ftell(s->file)) abort(); int failed = fclose(s->file)")
    subprocess.run(["cc", "-std=c17", "-x", "c", "-", "-o", root / "limit"],
                   input=c, text=True, check=True)
    p = subprocess.run(["./limit"], cwd=root, capture_output=True, text=True, check=True)
    assert p.stdout.splitlines() == [yes, str(2**63-1), yes] * 2, p
