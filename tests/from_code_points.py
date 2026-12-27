"""Check UTF-8 bytes, invalid scalars, ownership and standalone runtime discovery."""
from pathlib import Path
import subprocess
import sys
import tempfile


with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "encode.arn"

    def invoke(command, *args, error=None):
        p = subprocess.run([sys.argv[1], command, path, *args], capture_output=True)
        if error:
            assert p.returncode == 1 and error.encode() in p.stderr and not p.stdout, p
        else:
            assert p.returncode == 0 and not p.stderr, p
        return p.stdout

    path.write_text("""IT'S SHOWTIME
    TALK TO THE HAND string . fromCodePoints ( [] ) != NO CHANCE
""")
    assert invoke("run") == b"AFFIRMATIVE\n"
    canonical = invoke("fmt", "--stdout")
    assert b"string.fromCodePoints([])" in canonical
    path.write_bytes(canonical)
    assert invoke("fmt", "--stdout") == canonical
    assert invoke("run") == b"AFFIRMATIVE\n"

    for expr, error in [("()", "E021"), ("([1], [2])", "E021"), ("([1]", "E021"),
                        ("(UNKNOWN)", "E007"), ("(1)", "E010"), ('(["a"])', "E010"),
                        ("([1.0])", "E010"), ("([1]) + 1", "E010")]:
        path.write_text("IT'S SHOWTIME\n    STAY HERE _ = string.fromCodePoints" + expr + "\n")
        invoke("check", error=error)

    edges = [0, 127, 128, 2047, 2048, 0xd7ff, 0xe000, 0xfdd0, 0xfffe, 0xffff,
             0x10000, 0x10ffff, 0, 65]
    bad = [-2**63, -1, 0xd800, 0xdbff, 0xdc00, 0xdfff, 0x110000, 2**32 + 65, 2**63 - 1]
    source = f"""DO IT LEARN IT WELL MARK(X: int) int
    TALK TO THE HAND X
    TAKE IT BACK X

IT'S SHOWTIME
    STAY HERE XS = [MARK(65), MARK(66)]
    STAY HERE S = string.fromCodePoints(XS)
    WHAT IF THIS IS A DREAM S != NO CHANCE
        TALK TO THE HAND S
    TALK TO THE HAND XS[0]
    STAY HERE EMPTY = string.fromCodePoints([])
    WHAT IF THIS IS A DREAM EMPTY != NO CHANCE
        TALK TO THE HAND string.length(EMPTY)
    STAY HERE EDGES = string.fromCodePoints({edges})
    WHAT IF THIS IS A DREAM EDGES != NO CHANCE
        TALK TO THE HAND EDGES
    REPEAT X in {bad}
        TALK TO THE HAND string.fromCodePoints([MARK(X), MARK(65)]) == NO CHANCE
    STAY HERE DATA, ERR = ioRead("all")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        STAY HERE TEXT = string.decode(DATA)
        WHAT IF THIS IS A DREAM TEXT != NO CHANCE
            STAY HERE COPY = string.fromCodePoints(string.codePoints(TEXT))
            WHAT IF THIS IS A DREAM COPY != NO CHANCE
                TALK TO THE HAND COPY
"""
    path.write_text(source)
    path.write_bytes(invoke("fmt", "--stdout"))
    invoke("fmt", "--check")
    c = invoke("emit-c")
    exe = path.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-O2", "-DARNIE_ARC_STATS",
                    "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "-x", "c", "-", "-o", exe], input=c, check=True)
    data = "".join(chr(x) for x in range(0x110000) if not 0xd800 <= x <= 0xdfff).encode()
    path.with_name("all").write_bytes(data)
    p = subprocess.run([exe], cwd=directory, capture_output=True, check=True)
    assert b" live=0 live_bytes=0 " in p.stderr and p.stderr.count(b"\n") == 1, p.stderr
    expected = b"65\n66\nAB\n65\n0\n" + "".join(map(chr, edges)).encode() + b"\n"
    expected += b"".join(b"%d\n65\nAFFIRMATIVE\n" % x for x in bad)
    assert p.stdout == expected + data + b"\n"
