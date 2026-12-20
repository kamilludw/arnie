"""Native streaming CSV contracts and generated runtime checks."""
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


with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    path = root / "test.arn"
    for statement, code in [
        ('STAY HERE _, _ = ioCsvRead("bad")', 'E010'),
        ('STAY HERE _ = ioCsvWrite(1, [1])', 'E010'),
        ('STAY HERE _, _ = ioCsvIssue(1, )', 'E021'),
        ('STAY HERE ROW, _ = ioCsvRead(1)', 'E020'),
        ('STAY HERE ROW, ERR = ioCsvRead(1)\n    TALK TO THE HAND ROW[0]', 'E010'),
    ]:
        path.write_text("IT'S SHOWTIME\n    " + statement + "\n")
        invoke("emit-c", path, error=code)
    path.write_text("""LEARN IT WELL PURE() int
    STAY HERE _, _ = ioCsvRead(0)
    TAKE IT BACK 1

IT'S SHOWTIME
    TALK TO THE HAND PURE()
""")
    invoke("check", path, error="E018")
    path.write_text("""DO IT LEARN IT WELL MARK(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

IT'S SHOWTIME
    STAY HERE R, OPEN = ioReader("in")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE W, START = ioWriter("out")
        WHAT IF THIS IS A DREAM START == NO CHANCE
            STAY HERE _, WRONG = ioCsvRead(W)
            WHAT IF THIS IS A DREAM WRONG != NO CHANCE
                TALK TO THE HAND WRONG == IoError.Argument
            STAY HERE _, SKIP = ioReadSome(R, 2)
            WHAT IF THIS IS A DREAM SKIP == NO CHANCE
                TALK TO THE HAND AFFIRMATIVE
            REPEAT
                STAY HERE ROW, ERR = ioCsvRead(R)
                WHAT IF THIS IS A DREAM ERR != NO CHANCE
                    TALK TO THE HAND ERR == IoError.Encoding
                    STAY HERE WHY, BAD = ioCsvIssue(R)
                    WHAT IF THIS IS A DREAM BAD == NO CHANCE
                        TALK TO THE HAND WHY
                    ABORT MISSION
                WHAT IF THIS IS A DREAM list.length(ROW) == 0
                    STAY HERE EMPTY = ioCsvWrite(W, ROW)
                    WHAT IF THIS IS A DREAM EMPTY != NO CHANCE
                        TALK TO THE HAND EMPTY == IoError.Argument
                    ABORT MISSION
                TALK TO THE HAND ioCsvWrite(MARK(W), list.append(ROW, "{MARK(7)}")) == NO CHANCE
            STAY HERE N, POS = ioOffset(W)
            WHAT IF THIS IS A DREAM POS == NO CHANCE
                TALK TO THE HAND N
            TALK TO THE HAND ioClose(W) == NO CHANCE
        STAY HERE M, OFFSET = ioOffset(R)
        WHAT IF THIS IS A DREAM OFFSET == NO CHANCE
            TALK TO THE HAND M
        TALK TO THE HAND ioClose(R) == NO CHANCE
        STAY HERE _, CLOSED = ioCsvIssue(R)
        WHAT IF THIS IS A DREAM CLOSED != NO CHANCE
            TALK TO THE HAND CLOSED == IoError.Argument
""")
    canonical = invoke("fmt", path, "--stdout")
    path.write_text(canonical)
    assert invoke("fmt", path, "--stdout") == canonical
    c = invoke("emit-c", path)
    subprocess.run(["cc", "-std=c17", "-O1", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", "-DARNIE_ARC_STATS", "-x", "c",
                    "-", "-o", root / "prog"], input=c, text=True, check=True)
    yes = "AFFIRMATIVE"

    def run(data, rows=0, encoded=b"", problem=None):
        (root / "in").write_bytes(b"x\n" + data)
        p = subprocess.run(["./prog"], cwd=root, capture_output=True, text=True, timeout=10)
        expected = [yes, yes] + ["2", "7", yes] * rows + [yes]
        if problem:
            expected.append(problem)
        expected += [str(len(encoded)), yes, str(len(data)+2), yes, yes]
        assert p.returncode == 0 and p.stdout.splitlines() == expected, p
        assert "live=0 live_bytes=0" in p.stderr, p
        assert (root / "out").read_bytes() == encoded

    run(b"")
    run(b'\n,\r\n"a,\r\nb",', 3, b'"","7"\r\n"","","7"\r\n"a,\r\nb","","7"\r\n')
    large = b'x'*65535 + '😀'.encode() + b'\0'
    run(large, 1, b'"' + large + b'","7"\r\n')
    run(b'one,t"', problem="line 2, field 2: unexpected quote")
    run(b'one,"a\nb', problem="line 3, field 2: unterminated quote")
    run(b'one,\xff\n', problem="line 2, field 2: invalid UTF-8")
    run(b'one,\r', problem="line 2, field 2: expected LF after CR")
    run(b'one,"\xff\nb"', problem="line 2, field 2: invalid UTF-8")

example = "examples/csv/rows.arn"
invoke("fmt", example, "--check")
assert invoke("run", example) == Path("tests/output/rows.txt").read_text()
