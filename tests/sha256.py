"""Compare raw CommonCrypto results with RFC 6234 vectors and hashlib."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile


def invoke(command, source, error=None):
    path.write_text(source)
    p = subprocess.run([sys.argv[1], *command, path], text=True, capture_output=True)
    if error:
        assert p.returncode == 1 and not p.stdout and error in p.stderr, p
    else:
        assert p.returncode == 0 and not p.stderr, p
    return p.stdout


with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "main.arn"
    source = """LEARN IT WELL DIGEST(B: bytes) bytes
    TAKE IT BACK bytes . sha256 (B)

DO IT LEARN IT WELL MARK(B: bytes) bytes
    TALK TO THE HAND "once"
    TAKE IT BACK B

IT'S SHOWTIME
    STAY HERE DATA, ERR = ioRead("input")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        STAY HERE RESULT = DIGEST(MARK(DATA))
        STAY HERE _ = ioStdout(RESULT)
        STAY HERE _ = ioStdout(DATA)
    I GUESS NOT
        ioStatus(1)
"""
    canonical = invoke(["fmt", "--stdout"], source)
    assert "bytes.sha256(B)" in canonical and invoke(["fmt", "--stdout"], canonical) == canonical
    c = invoke(["emit-c"], canonical)
    assert "CC_SHA256" in c
    assert "CC_SHA256" not in invoke(["emit-c"], source.replace("bytes . sha256 (B)", "B"))
    exe = path.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-O1", "-DARNIE_ARC_STATS",
                    "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "-x", "c", "-", "-o", exe], input=c, text=True, check=True)
    # https://www.rfc-editor.org/rfc/rfc6234.html, SHA-256 tests 1 through 3
    vectors = {
        b"abc": "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
        b"abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq":
            "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1",
        b"a" * 1_000_000: "cdc76e5c9914fb9281a1c7e284d73e67f1809a48a497200e046d39ccc7112cd0",
    }
    binary = bytes(range(256)) * 257
    for data in [*vectors, *(binary[:n] for n in (0, 55, 56, 63, 64, 65, 256, 65535, 65536, 65537))]:
        expected = hashlib.sha256(data).digest()
        if data in vectors:
            assert expected.hex() == vectors[data]
        (path.parent / "input").write_bytes(data)
        p = subprocess.run([exe], cwd=tmp, capture_output=True, timeout=10)
        assert p.returncode == 0 and b"live=0 live_bytes=0 " in p.stderr, p.stderr
        assert p.stdout == b"once\n" + expected + data, len(data)

    for expr, error in [
        ('bytes.sha256("abc")', "2:32: E010: expected bytes"),
        ("bytes.sha256()", "E021: missing built-in argument"),
        ('bytes.sha256(bytes.encode(""), 1)', "E021: expected ')'"),
        ('bytes.SHA256(bytes.encode(""))', "E004"),
        ('string.sha256("")', "E004"),
    ]:
        invoke(["check"], f"IT'S SHOWTIME\n    STAY HERE _ = {expr}\n", error)
    invoke(["check"], """IT'S SHOWTIME
    STAY HERE B, ERR = ioRead("input")
    STAY HERE _ = bytes.sha256(B)
""", "3:32: E010: check that the error is NO CHANCE")
