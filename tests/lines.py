"""Check bounded reads with a four-byte stdio buffer and binary input."""
import subprocess
import sys
import tempfile
from pathlib import Path


def invoke(command, source, error=None):
    path.write_text(source)
    p = subprocess.run([sys.argv[1], *command, path], capture_output=True, text=True)
    if error:
        assert p.returncode == 1 and error in p.stderr, p
    else:
        assert p.returncode == 0 and not p.stderr, p
    return p.stdout


with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    path = root / "main.arn"
    source = """DO IT LEARN IT WELL MARK(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

IT'S SHOWTIME
    STAY HERE R, OPEN = ioReader("in")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE _, _, BAD = ioReadLine(R, -1)
        WHAT IF THIS IS A DREAM BAD != NO CHANCE
            TALK TO THE HAND BAD == IoError.Argument
        STAY HERE _, _, BIG = ioReadLine(R, 65537)
        WHAT IF THIS IS A DREAM BIG != NO CHANCE
            TALK TO THE HAND BIG == IoError.Argument
        STAY HERE DATA, FOUND, ERR = ioReadLine(MARK(R), MARK(3))
        WHAT IF THIS IS A DREAM ERR == NO CHANCE
            TALK TO THE HAND FOUND
            TALK TO THE HAND ioStdout(DATA) == NO CHANCE
        STAY HERE _, _, LONG = ioReadLine(R, 2)
        WHAT IF THIS IS A DREAM LONG != NO CHANCE
            TALK TO THE HAND LONG == IoError.Argument
        STAY HERE PART, ISSUE = ioReadChunk(R, 1)
        WHAT IF THIS IS A DREAM ISSUE == NO CHANCE
            TALK TO THE HAND ioStdout(PART) == NO CHANCE
        STAY HERE END, LAST, E = ioReadLine(R, 65536)
        WHAT IF THIS IS A DREAM E == NO CHANCE
            TALK TO THE HAND LAST
            TALK TO THE HAND ioStdout(END) == NO CHANCE
        STAY HERE _, MORE, DONE = ioReadLine(R, 0)
        WHAT IF THIS IS A DREAM DONE == NO CHANCE
            TALK TO THE HAND MORE
        STAY HERE N, BAD_POS = ioOffset(R)
        WHAT IF THIS IS A DREAM BAD_POS == NO CHANCE
            TALK TO THE HAND N
        TALK TO THE HAND ioClose(R) == NO CHANCE
        STAY HERE _, _, CLOSED = ioReadLine(R, 1)
        WHAT IF THIS IS A DREAM CLOSED != NO CHANCE
            TALK TO THE HAND CLOSED == IoError.Argument
"""
    canonical = invoke(["fmt", "--stdout"], source)
    assert invoke(["fmt", "--stdout"], canonical) == canonical
    (root / "main.c").write_text(invoke(["emit-c"], canonical))
    (root / "probe.c").write_text("""#include <stdio.h>
#include <stdlib.h>
static FILE *tiny(const char *name, const char *mode) {
    static char buffer[4];
    FILE *file = fopen(name, mode);
    if (!file || setvbuf(file, buffer, _IOFBF, sizeof buffer)) abort();
    return file;
}
#define fopen tiny
#include "main.c"
""")
    subprocess.run(["cc", "-std=c17", "-O2", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", "probe.c", "-o", "probe"], cwd=d, check=True)
    yes = b"AFFIRMATIVE\n"
    for excess in [b"abc\n", b"ab\r\r\n", b"x" * 1000000 + b"\r\n"]:
        final = b"y" * 65534 + b"\r\r"
        data = b"\x00\xffz\r\n" + excess + b"Q" + final
        (root / "in").write_bytes(data)
        p = subprocess.run(["./probe"], cwd=d, capture_output=True, timeout=10)
        expected = (yes * 2 + b"1\n3\n" + yes + data[:3] + yes * 2 + b"Q" + yes * 2
                    + data[-65536:] + yes + b"NEGATIVE\n" + str(len(data)).encode() + b"\n" + yes * 2)
        assert p.returncode == 0 and not p.stderr and p.stdout == expected, (p.stderr, p.stdout[:160])
    for args, error in [('1', 'E021'), ('1, 2, 3', 'E021'), ("1, ", "E004: expected identifier"), ('"x", 1', 'E010'), ('1, "x"', 'E010')]:
        invoke(["check"], f"IT'S SHOWTIME\n    STAY HERE _, _, _ = ioReadLine({args})\n", error)
    for target in ["bytes.length(DATA)", "FOUND"]:
        invoke(["check"], f"""IT'S SHOWTIME
    STAY HERE DATA, FOUND, ERR = ioReadLine(0, 1)
    TALK TO THE HAND {target}
""", "E010")
    invoke(["check"], """LEARN IT WELL PURE() int
    STAY HERE _, _, _ = ioReadLine(0, 1)
    TAKE IT BACK 1

IT'S SHOWTIME
    TALK TO THE HAND PURE()
""", "E018")
    assert invoke(["run"], """IT'S SHOWTIME
    STAY HERE _, _, BAD = ioReadLine(0, 1)
    WHAT IF THIS IS A DREAM BAD != NO CHANCE
        TALK TO THE HAND BAD == IoError.Argument
""") == "AFFIRMATIVE\n"
    assert invoke(["test"], """COME OVER AND FIND OUT "latch a failed line read through close"
    NO FEAR ioFixture("fault", bytes.encode("x"), 0, 0, NEGATIVE) == NO CHANCE
    STAY HERE R, OPEN = ioReader("fault")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE _, _, BAD = ioReadLine(R, 3)
        WHAT IF THIS IS A DREAM BAD != NO CHANCE
            NO FEAR BAD == IoError.Read
        I GUESS NOT
            NO FEAR NEGATIVE
        STAY HERE CLOSE = ioClose(R)
        WHAT IF THIS IS A DREAM CLOSE != NO CHANCE
            NO FEAR CLOSE == IoError.Read
        I GUESS NOT
            NO FEAR NEGATIVE
    I GUESS NOT
        NO FEAR NEGATIVE
""") == "PASS latch a failed line read through close\n1 passed, 0 failed\n"
