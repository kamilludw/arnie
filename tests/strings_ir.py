"""Run checked byte operations and interpolation through both backends."""
from pathlib import Path
import subprocess
import sys
import tempfile


def run(*args, status=0):
    p = subprocess.run(args, capture_output=True, timeout=30)
    assert p.returncode == status, p
    if status:
        assert p.stderr and not p.stdout, p
        return p.stderr
    assert not p.stderr, p
    return p.stdout


library = """DO IT LEARN IT WELL mark(n: int) int
    TALK TO THE HAND n
    TAKE IT BACK n

IT'S SHOWTIME
    STAY HERE data = bytes.encode(string.concat("é", "🦋"))
    STAY HERE raw = bytes.concat(bytes.fromInt(0), bytes.slice(data, mark(0), mark(6)))
    TALK TO THE HAND bytes.at(raw, 0)
    TALK TO THE HAND bytes.length(bytes.slice(raw, 7, 7))
    STAY HERE text = string.decode(raw)
    WHAT IF THIS IS A DREAM text != NO CHANCE
        TALK TO THE HAND string.length(text)
        TALK TO THE HAND text
    TALK TO THE HAND string.decode(bytes.slice(raw, 1, 2)) == NO CHANCE
    TALK TO THE HAND string.decode(bytes.fromInt(255)) == NO CHANCE
    TALK TO THE HAND int.parse("9223372036854775808") == NO CHANCE
    STAY HERE n = int.parse("-9223372036854775808")
    WHAT IF THIS IS A DREAM n != NO CHANCE
        TALK TO THE HAND string.fromInt(n)
    TALK TO THE HAND string.fromFloat(1.5)
"""
interpolation = r'''DO IT LEARN IT WELL tag(n: int) string
    TALK TO THE HAND n
    TAKE IT BACK string.fromInt(n)

IT'S SHOWTIME
    TALK TO THE HAND "\{🦋\}"
    TALK TO THE HAND "{tag(1)}{string.concat("a", "{tag(2)}")} {NEGATIVE} {1.5} {3}\t\"\\"
    TALK TO THE HAND "{map.length({"x": 2})}"
    TALK TO THE HAND "{""}"
'''
entry = "IT'S SHOWTIME\n    TALK TO THE HAND "
compiler = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    src, code, binary = (root / name for name in ("main.arn", "main.c", "run"))

    def compare(source, expected, allocations=None):
        src.write_text(source)
        src.write_bytes(run(compiler, "fmt", src, "--stdout"))
        run(compiler, "fmt", src, "--check")
        for action in ("emit-c", "emit-ir"):
            code.write_bytes(run(compiler, action, src))
            assert code.read_bytes() == run(compiler, action, src)
            run("cc", "-std=c17", "-DARNIE_ARC_STATS", "-fsanitize=address,undefined",
                "-fno-sanitize-recover=all", code, "-o", binary)
            if allocations is None:
                assert run(binary, status=1) == expected
                continue
            p = subprocess.run([binary], capture_output=True, timeout=5)
            assert p.returncode == 0 and p.stdout == expected, p
            assert p.stderr.startswith(f"ARC allocations={allocations} live=0 live_bytes=0 ".encode()), p
            print(action, p.stderr.decode(), end="")

    compare(entry + "bytes.length(bytes.fromInt(0))\n", b"1\n", 0)
    compare(entry + 'bytes.length(bytes.slice(bytes.encode("ab"), 1, 2))\n', b"1\n", 0)
    compare(entry + "bytes.length(bytes.slice(bytes.fromInt(255), 0, 1))\n", b"1\n", 0)
    compare(library, "0\n6\n0\n0\n3\n\0é🦋\nAFFIRMATIVE\nAFFIRMATIVE\nAFFIRMATIVE\n-9223372036854775808\n1.5\n".encode(), 4)
    compare(interpolation, '{🦋}\n1\n2\n1a2 NEGATIVE 1.5 3\t"\\\n1\n\n'.encode(), 7)
    for expr in ('bytes.at(bytes.encode(""), 0)', 'bytes.fromInt(-1)', 'bytes.fromInt(256)',
                 'bytes.slice(bytes.encode("a"), 1, 0)'):
        if not expr.startswith("bytes.at"):
            expr = f"bytes.length({expr})"
        compare(entry + expr + "\n", b"line 2: byte range out of bounds\n")
    for expr in ('"{}"', '"{1"', '"\\q"', '"{bytes.encode("x")}"', 'bytes.at("x", 0)',
                 'string.decode(1)', '"{missing}"'):
        src.write_text(entry + expr + "\n")
        assert run(compiler, "emit-ir", src, status=1) == run(compiler, "emit-c", src, status=1)
