"""Exercise a live pipe and the shared stdio cursor on each native driver."""
from pathlib import Path
import select
import subprocess
import sys
import tempfile


def invoke(*args):
    p = subprocess.run([sys.argv[1], *args], capture_output=True, text=True, timeout=20)
    assert p.returncode == 0 and not p.stderr, p
    return p.stdout


program = """IT'S SHOWTIME
    STAY HERE R, OPEN = ioReader("/dev/stdin")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE EMPTY, ZERO = ioReadSome(R, 0)
        WHAT IF THIS IS A DREAM ZERO == NO CHANCE
            TALK TO THE HAND bytes.length(EMPTY)
        TALK TO THE HAND ioStdout(bytes.encode("ready")) == NO CHANCE
        STAY HERE LINE, PRESENT, FIRST = ioReadLine(R, 1)
        WHAT IF THIS IS A DREAM FIRST == NO CHANCE
            TALK TO THE HAND PRESENT && LINE == bytes.encode("a")
        STAY HERE PAIR, SECOND = ioReadSome(R, 2)
        WHAT IF THIS IS A DREAM SECOND == NO CHANCE
            TALK TO THE HAND PAIR == bytes.encode("bc")
        STAY HERE MORE, THIRD = ioReadSome(R, 65536)
        WHAT IF THIS IS A DREAM THIRD == NO CHANCE
            TALK TO THE HAND MORE == bytes.encode("de")
        TALK TO THE HAND ioStdout(bytes.encode("line")) == NO CHANCE
        STAY HERE HEAD, FOURTH = ioReadChunk(R, 1)
        WHAT IF THIS IS A DREAM FOURTH == NO CHANCE
            TALK TO THE HAND HEAD == bytes.encode("f")
        STAY HERE TAIL, FIFTH = ioReadSome(R, 8)
        WHAT IF THIS IS A DREAM FIFTH == NO CHANCE
            TALK TO THE HAND TAIL == bytes.encode("gh")
        STAY HERE N, ISSUE = ioOffset(R)
        WHAT IF THIS IS A DREAM ISSUE == NO CHANCE
            TALK TO THE HAND N
        TALK TO THE HAND ioStdout(bytes.encode("chunk")) == NO CHANCE
        STAY HERE RECORD, FOUND, SIXTH = ioReadExact(R, 4)
        WHAT IF THIS IS A DREAM SIXTH == NO CHANCE
            TALK TO THE HAND FOUND && RECORD == bytes.encode("ijkl")
        TALK TO THE HAND ioStdout(bytes.encode("exact")) == NO CHANCE
        STAY HERE LAST, END = ioReadSome(R, 8)
        WHAT IF THIS IS A DREAM END == NO CHANCE
            TALK TO THE HAND bytes.length(LAST)
        STAY HERE TOTAL, BAD = ioOffset(R)
        WHAT IF THIS IS A DREAM BAD == NO CHANCE
            TALK TO THE HAND TOTAL
        TALK TO THE HAND ioClose(R) == NO CHANCE
"""

fault = """COME OVER AND FIND OUT "partial device error"
    NO FEAR ioFixture("in", bytes.encode("abc"), 0, 2, NEGATIVE) == NO CHANCE
    STAY HERE R, OPEN = ioReader("in")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE _, ERR = ioReadSome(R, 8)
        WHAT IF THIS IS A DREAM ERR != NO CHANCE
            NO FEAR ERR == IoError.Read
        I GUESS NOT
            NO FEAR NEGATIVE
        STAY HERE N, BAD = ioOffset(R)
        WHAT IF THIS IS A DREAM BAD == NO CHANCE
            NO FEAR N == 2
        I GUESS NOT
            NO FEAR NEGATIVE
        STAY HERE _, AGAIN = ioReadSome(R, 0)
        WHAT IF THIS IS A DREAM AGAIN != NO CHANCE
            NO FEAR AGAIN == IoError.Read
        I GUESS NOT
            NO FEAR NEGATIVE
        NO FEAR ioClose(R) != NO CHANCE
    I GUESS NOT
        NO FEAR NEGATIVE
"""


def expect(p, data):
    while data:
        assert select.select([p.stdout], [], [], 4)[0], data
        got = p.stdout.read(len(data))
        assert got and data.startswith(got), (got, data)
        data = data[len(got):]


with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "live.arn"
    binary = path.with_suffix("")
    path.write_text(fault)
    invoke("test", path)
    path.write_text(program)
    canonical = invoke("fmt", path, "--stdout")
    path.write_text(canonical)
    assert invoke("fmt", path, "--stdout") == canonical
    invoke("build", path, "-o", binary)
    with subprocess.Popen([binary], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, bufsize=0) as p:
        try:
            yes = b"AFFIRMATIVE\n"
            expect(p, b"0\nready")
            p.stdin.write(b"a\nbcde")
            expect(p, yes * 4 + b"line")
            p.stdin.write(b"fgh")
            expect(p, yes * 3 + b"9\nchunk")
            p.stdin.write(b"ij")
            assert not select.select([p.stdout], [], [], 0.1)[0]
            p.stdin.write(b"kl")
            expect(p, yes * 2 + b"exact")
            out, err = p.communicate(timeout=4)
            assert not p.returncode and not err and out == yes + b"0\n13\n" + yes, (out, err)
        finally:
            if p.poll() is None:
                p.kill()
