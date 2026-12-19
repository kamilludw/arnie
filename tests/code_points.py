"""Full scalar range, unsigned decoding, malformed bytes and list ownership."""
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
    path = Path(d) / "points.arn"
    source = """DO IT LEARN IT WELL MARK(S: string) string
    TALK TO THE HAND -1
    TAKE IT BACK string.concat(S, "")

IT'S SHOWTIME
    STAY HERE DATA, ERR = ioRead("data")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        STAY HERE S = string.decode(DATA)
        WHAT IF THIS IS A DREAM S != NO CHANCE
            STAY HERE VALUES = string.codePoints(MARK(S))
            TALK TO THE HAND list.length(VALUES)
            REPEAT CP in VALUES
                TALK TO THE HAND CP
        I GUESS NOT
            TALK TO THE HAND "invalid"
"""
    c = invoke(["emit-c"], source)
    assert "UNICODE LICENSE V3" not in c
    exe = path.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-O2", "-DARNIE_ARC_STATS",
                    "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "-x", "c", "-", "-o", exe], input=c, text=True, check=True)

    def verify(data, expected):
        path.with_name("data").write_bytes(data)
        p = subprocess.run([exe], cwd=d, capture_output=True, check=True, text=True)
        assert " live=0 live_bytes=0 " in p.stderr and p.stderr.count("\n") == 1, p.stderr
        assert p.stdout.splitlines() == list(map(str, expected)), p

    points = [0, 127, 128, 2047, 2048, 0xd7ff, 0xe000, 0xffff, 65536, 0x10ffff]
    verify("".join(map(chr, points)).encode(), [-1, len(points), *points])
    verify(b"", [-1, 0])
    for bad in ("80", "c080", "eda080", "f4908080", "f09f"):
        verify(bytes.fromhex(bad), ["invalid"])
    for arg, code in [('1', 'E010'), ('bytes.encode("x")', 'E010'),
                      ('', 'E021'), ('"a", "b"', 'E021')]:
        invoke(["check"], "IT'S SHOWTIME\n    STAY HERE _ = string.codePoints(" + arg + ")\n", code)
    spaced = """IT'S SHOWTIME
    REPEAT CP in string . codePoints ( "é🦋" )
        TALK TO THE HAND CP
"""
    assert invoke(["run"], spaced) == "101\n769\n129419\n"
    canonical = invoke(["fmt", "--stdout"], spaced)
    assert invoke(["fmt", "--stdout"], canonical) == canonical
    assert invoke(["run"], canonical) == "101\n769\n129419\n"
