"""Check fixed-length comparison, public lengths and native library selection."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def invoke(source, *command, error=None):
    path.write_text(source)
    p = subprocess.run([sys.argv[1], command[0], path, *command[1:]], text=True, capture_output=True)
    if error:
        assert "private" not in p.stdout + p.stderr
        assert p.returncode == 1 and not p.stdout and error in p.stderr, p
        return p.stderr
    assert p.returncode == 0 and not p.stderr, p
    return p.stdout


source = """LEARN IT WELL SAME(A: bytes, B: bytes) bool
    TAKE IT BACK bytes . equalConstantTime (A, B)

DO IT LEARN IT WELL MARK(B: bytes, LABEL: string) bytes
    TALK TO THE HAND LABEL
    TAKE IT BACK B

IT'S SHOWTIME
    STAY HERE A, ERR = ioRead("left")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        STAY HERE B, OTHER = ioRead("right")
        WHAT IF THIS IS A DREAM OTHER == NO CHANCE
            TALK TO THE HAND bytes.equalConstantTime(MARK(A, "first"), MARK(B, "second"))
            TALK TO THE HAND SAME(A, B)
            STAY HERE _ = ioStdout(A)
            STAY HERE _ = ioStdout(B)
"""

with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "main.arn"
    canonical = invoke(source, "fmt", "--stdout")
    assert "bytes.equalConstantTime(A, B)" in canonical
    assert invoke(canonical, "fmt", "--stdout") == canonical
    c = invoke(source, "emit-c")
    assert "timingsafe_bcmp(" in c
    assert "timingsafe_bcmp" not in invoke(source.replace("equalConstantTime", "hasPrefix"), "emit-c")
    exe = path.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-O2", "-DARNIE_ARC_STATS",
                    "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "-x", "c", "-", "-o", exe], input=c, text=True, check=True)
    assert "_timingsafe_bcmp" in subprocess.check_output(["nm", "-u", exe], text=True)
    vectors = [(b"", b""), (b"", b"\0"), (b"\0", b""), (b"\xff", b"\0")]
    for n in (1, 32, 65537):
        a = (bytes(range(256)) * 257)[:n]
        vectors.extend([(a, a), (a, a[:-1]), (a[:-1], a)])
        for i in {0, n // 2, n - 1}:
            vectors.append((a, a[:i] + bytes([a[i] ^ 128]) + a[i + 1:]))
    for a, b in vectors:
        (path.parent / "left").write_bytes(a)
        (path.parent / "right").write_bytes(b)
        p = subprocess.run([exe], cwd=tmp, capture_output=True, timeout=10)
        expected = b"AFFIRMATIVE\n" if a == b else b"NEGATIVE\n"
        assert p.returncode == 0 and b"live=0 live_bytes=0 " in p.stderr, p.stderr
        assert p.stdout == b"first\nsecond\n" + expected * 2 + a + b

    prefix = "IT'S SHOWTIME\n    STAY HERE _ = "
    for args in ['"private", bytes.encode("x")', 'bytes.encode("x"), "private"']:
        code = prefix + "bytes.equalConstantTime(" + args + ")\n"
        invoke(code, "check", error="E010: expected bytes")
        err = json.loads(invoke(code, "check", "--json", error="E010"))
        assert err["version"] == 2 and code[err["start"]:err["end"]] == '"private"'
    for expr, error in [
        ("bytes.equalConstantTime()", "E021: missing built-in argument"),
        ('bytes.equalConstantTime(bytes.encode("x"))', "E021"),
        ('bytes.equalConstantTime(bytes.encode("x"), bytes.encode("x"), 1)', "E021"),
        ("bytes.EqualConstantTime()", "E004"),
        ("string.equalConstantTime()", "E004"),
    ]:
        invoke(prefix + expr + "\n", "check", error=error)
    invoke("""IT'S SHOWTIME
    STAY HERE A, ERR = ioRead("left")
    STAY HERE _ = bytes.equalConstantTime(A, A)
""", "check", error="E010: check that the error is NO CHANCE")
