"""Split records at stdio refills, check live delivery and count locking reads."""
from pathlib import Path
import json
import select
import subprocess
import sys
import tempfile


def invoke(*args):
    p = subprocess.run([sys.argv[1], *args], capture_output=True, timeout=20)
    assert p.returncode == 0 and not p.stderr, p
    return p.stdout


program = r"""IT'S SHOWTIME
    STAY HERE R, OPEN = ioReader("/dev/stdin")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE HEADER, PRESENT, LINE = ioReadLine(R, 3)
        WHAT IF THIS IS A DREAM LINE == NO CHANCE
            TALK TO THE HAND PRESENT && HEADER == bytes.encode("a\0b")
        STAY HERE ROW, CSV = ioCsvRead(R)
        WHAT IF THIS IS A DREAM CSV == NO CHANCE
            TALK TO THE HAND ROW == ["a\"b", "雪\n😀"]
        STAY HERE VALUE, FOUND, JSON = ioJsonRead(R, 64)
        WHAT IF THIS IS A DREAM JSON == NO CHANCE
            TALK TO THE HAND FOUND && VALUE == ["s:😀𝄞"]
        STAY HERE NUMBER, SEEN, NEXT = ioJsonRead(R, 2)
        WHAT IF THIS IS A DREAM NEXT == NO CHANCE
            TALK TO THE HAND SEEN && NUMBER == ["42"]
        STAY HERE SEP, CHUNK = ioReadChunk(R, 1)
        WHAT IF THIS IS A DREAM CHUNK == NO CHANCE
            TALK TO THE HAND SEP == bytes.encode("\n")
        REPEAT
            STAY HERE TOKEN, XML = ioXmlRead(R)
            WHAT IF THIS IS A DREAM XML != NO CHANCE
                TALK TO THE HAND "XML failure"
                ABORT MISSION
            WHAT IF THIS IS A DREAM list.length(TOKEN) == 0
                ABORT MISSION
            REPEAT S in TOKEN
                TALK TO THE HAND S
        STAY HERE POS, STATUS = ioOffset(R)
        WHAT IF THIS IS A DREAM STATUS == NO CHANCE
            TALK TO THE HAND POS
        TALK TO THE HAND ioClose(R) == NO CHANCE
        WHAT IF THIS IS A DREAM CSV == NO CHANCE
            TALK TO THE HAND ROW[1]
"""

probe = r"""
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdlib.h>
static int calls;
static FILE *tiny(const char *name, const char *mode) {
    static char buffer[128];
    FILE *file = fopen(name,mode);
    int n = atoi(getenv("CAPACITY"));
    if (!file || n < 1 || n > 128 || setvbuf(file,buffer,_IOFBF,n)) abort();
    return file;
}
#define fopen tiny
#undef fgetc
#define fgetc(file) (++calls, fgetc(file))
#define main program
#include "main.c"
#undef main
int main(int argc, char **argv) {
    setbuf(stdout,NULL);
    int result = program(argc,argv);
    fprintf(stderr,"calls=%d\n",calls);
    return result;
}
"""

yes = b"AFFIRMATIVE\n"
steps = [(b"a\0b\r\n", yes),
         ('"a""b","雪\n😀"\r\n'.encode(), yes),
         ('"😀\\uD834\\uDD1E"'.encode(), yes),
         (b"42\n", yes * 2),
         ("<root k='a&amp;b'>".encode(), b"start\nroot\nk\na&b\n"),
         ("雪&#x1F600;</root>".encode(), "text\n雪😀\nend\nroot\n".encode())]
wire = b"".join(data for data, _ in steps)
tail = f"{len(wire)}\nAFFIRMATIVE\n雪\n😀\n".encode()


def run(capacity, live):
    with subprocess.Popen([exe], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, env={"CAPACITY": str(capacity)}, bufsize=0) as p:
        try:
            if live:
                for data, expected in steps:
                    for byte in data:
                        p.stdin.write(bytes([byte]))
                    while expected:
                        assert select.select([p.stdout], [], [], 5)[0], expected
                        got = p.stdout.read(len(expected))
                        assert got and expected.startswith(got), (got, expected)
                        expected = expected[len(got):]
                out, err = p.communicate(timeout=5)
                assert out == tail, (out, err)
            else:
                out, err = p.communicate(wire, timeout=5)
                assert out == b"".join(v for _, v in steps) + tail, (out, err)
            assert not p.returncode and b" live=0 live_bytes=0 " in err, err
            return int(err.split(b"calls=")[-1])
        finally:
            if p.poll() is None:
                p.kill()


def failures():
    for kind, targets, call, data in [
        ("line", "_, _,", "ioReadLine(R, 1)", "abcd"),
        ("csv", "_,", "ioCsvRead(R)", '"a""'),
        ("json", "_, _,", "ioJsonRead(R, 64)", '"\\u12'),
        ("xml", "_,", "ioXmlRead(R)", "<root k='&amp"),
    ]:
        yield f"""COME OVER AND FIND OUT "{kind} transfer failure"
    NO FEAR ioFixture("in", bytes.encode({json.dumps(data)}), 1, {len(data)}, NEGATIVE) == NO CHANCE
    STAY HERE R, OPEN = ioReader("in")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE {targets} ERR = {call}
        WHAT IF THIS IS A DREAM ERR != NO CHANCE
            NO FEAR ERR == IoError.Read
        I GUESS NOT
            NO FEAR NEGATIVE
        STAY HERE N, BAD = ioOffset(R)
        WHAT IF THIS IS A DREAM BAD == NO CHANCE
            NO FEAR N == {len(data)}
        I GUESS NOT
            NO FEAR NEGATIVE
        STAY HERE CLOSED = ioClose(R)
        WHAT IF THIS IS A DREAM CLOSED != NO CHANCE
            NO FEAR CLOSED == IoError.Read
        I GUESS NOT
            NO FEAR NEGATIVE
    I GUESS NOT
        NO FEAR NEGATIVE
"""


with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "main.arn"
    exe = path.with_suffix("")
    path.write_text("\n".join(failures()))
    assert invoke("test", path).endswith(b"4 passed, 0 failed\n")
    path.write_text(program)
    path.write_bytes(invoke("fmt", path, "--stdout"))
    invoke("fmt", path, "--check")
    path.with_suffix(".c").write_bytes(invoke("emit-c", path))
    subprocess.run(["cc", "-std=c17", "-O1", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", "-DARNIE_ARC_STATS", "-x", "c", "-",
                    "-o", exe], cwd=d, input=probe.encode(), check=True)
    counts = [run(n, False) for n in (1, 2, 3, 4, 7, 16, 128)]
    counts.append(run(128, True))
    assert not any(counts), counts
