"""Native streaming JSON contracts and generated runtime checks."""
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
        ('STAY HERE _, _, _ = ioJsonRead("bad", 1)', 'E010'),
        ('STAY HERE _, _, _ = ioJsonRead(1, "bad")', 'E010'),
        ('STAY HERE _, _ = ioJsonIssue(1, )', 'E021'),
        ('STAY HERE ROW, _, _ = ioJsonRead(1, 1)', 'E020'),
        ('STAY HERE _, FOUND, ERR = ioJsonRead(1, 1)\n    TALK TO THE HAND FOUND', 'E010'),
        ('STAY HERE ROW, _, ERR = ioJsonRead(1, 1)\n    TALK TO THE HAND ROW[0]', 'E010'),
    ]:
        path.write_text("IT'S SHOWTIME\n    " + statement + "\n")
        invoke("emit-c", path, error=code)
    path.write_text("""LEARN IT WELL PURE() int
    STAY HERE _, _, _ = ioJsonRead(0, 1)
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
        STAY HERE _, _, BAD = ioJsonRead(MARK(R), MARK(0))
        WHAT IF THIS IS A DREAM BAD != NO CHANCE
            TALK TO THE HAND BAD == IoError.Argument
        REPEAT
            STAY HERE TOKENS, FOUND, ERR = ioJsonRead(R, 256)
            WHAT IF THIS IS A DREAM ERR != NO CHANCE
                TALK TO THE HAND ERR == IoError.Encoding
                STAY HERE WHY, ISSUE = ioJsonIssue(R)
                WHAT IF THIS IS A DREAM ISSUE == NO CHANCE
                    TALK TO THE HAND WHY
                ABORT MISSION
            WHAT IF THIS IS A DREAM FOUND == NEGATIVE
                TALK TO THE HAND list.length(TOKENS)
                ABORT MISSION
            STAY HERE TEXT = string.jsonEncode(TOKENS)
            WHAT IF THIS IS A DREAM TEXT != NO CHANCE
                TALK TO THE HAND TEXT
            STAY HERE N, POS = ioOffset(R)
            WHAT IF THIS IS A DREAM POS == NO CHANCE
                TALK TO THE HAND N
        TALK TO THE HAND ioClose(R) == NO CHANCE
""")
    canonical = invoke("fmt", path, "--stdout")
    path.write_text(canonical)
    assert invoke("fmt", path, "--stdout") == canonical
    c = invoke("emit-c", path)
    subprocess.run(["cc", "-std=c17", "-O1", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", "-DARNIE_ARC_STATS", "-x", "c",
                    "-", "-o", root / "prog"], input=c, text=True, check=True)

    def run(data, *values, problem=None):
        (root / "in").write_bytes(data)
        p = subprocess.run(["./prog"], cwd=root, capture_output=True, text=True, timeout=10)
        expected = ["1", "0", "AFFIRMATIVE", *map(str, values)]
        expected += ["AFFIRMATIVE", problem] if problem else ["0"]
        assert p.returncode == 0 and p.stdout.splitlines() == expected + ["AFFIRMATIVE"], p
        assert "live=0 live_bytes=0" in p.stderr, p

    run(b" \n")
    run(b'1{}true [null] ', "1", 1, "{}", 3, "true", 7, "[null]", 14)
    run(b'-2.0E+3 \n[1,]', "-2.0E+3", 7, problem="byte 12: value")
    run(b'{"x":0,"x":1}', problem="byte 7: duplicate key")
    run(b'"\xff"', problem="byte 1: invalid UTF-8")
    run(b'123.', problem="byte 4: digit")
    run(b'['*65, problem="byte 64: depth")
    full = b'['*64 + b']'*64
    run(full, full.decode(), 128)
    run(b'1'*256+b'[]', "1"*256, 256, "[]", 258)
    run(b'1'*257, problem="byte 256: size")
    run(b'"'+b'x'*255+b'"', problem="byte 256: size")
    # Force the size boundary through every byte of a valid scalar and escape.
    for scalar in ["😀", "雪", "é", r"\uD834\uDD1E"]:
        data = scalar.encode()
        for room in range(len(data)+1):
            run(b'"' + b'x'*(255-room) + data + b'"', problem="byte 256: size")
    run(b'"'+b'x'*253+b'\xf0x"', problem="byte 254: invalid UTF-8")
    value = '"😀\\uD834\\uDD1E"'.encode()
    for split in range(1, len(value)):
        length = 65536 - split + len(value)
        run(b" "*(65536-split)+value, '"😀𝄞"', length)

example = "examples/json/stream.arn"
invoke("fmt", example, "--check")
assert invoke("run", example) == Path("tests/output/json_stream.txt").read_text()

if "--measure" in sys.argv:
    import os
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        source = root / "examples/json/values.txt"
        source.parent.mkdir(parents=True)
        subprocess.run(["cc", "-std=c17", "-O2", "-DARNIE_ARC_STATS", "-x", "c",
                        "-", "-o", root / "count"], input=invoke("emit-c", example),
                       text=True, check=True)
        for width, counts in [(64, (1, 10000, 1000000)), (65536, (1, 100, 1000))]:
            # A single array of alternating zeros and commas exercises token storage.
            value = b"[0" + b",0" * ((width-4)//2) + b" ]"
            for count in counts:
                with source.open("wb") as f:
                    for _ in range(count):
                        f.write(value)
                p = subprocess.Popen(["./count"], cwd=root, stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE)
                _, status, usage = os.wait4(p.pid, 0)
                p.returncode = os.waitstatus_to_exitcode(status)
                out, err = p.communicate()
                assert p.returncode == 0 and int(out) == (width-1)*count, (out, err)
                assert b"live=0 live_bytes=0" in err, err
                print(width, count, usage.ru_maxrss * (1 if sys.platform == "darwin" else 1024))
