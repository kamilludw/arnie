"""Exercise public RFC 4231 vectors, binary buffers and diagnostic redaction."""
import hmac
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def invoke(source, *command, error=None):
    path.write_text(source)
    p = subprocess.run([sys.argv[1], command[0], path, *command[1:]], text=True, capture_output=True)
    if error:
        assert "Jefe" not in p.stdout + p.stderr and "Hi There" not in p.stdout + p.stderr
        assert p.returncode == 1 and not p.stdout and error in p.stderr, p
        return p.stderr
    assert p.returncode == 0 and not p.stderr, p
    return p.stdout


source = """LEARN IT WELL TAG(K: bytes, M: bytes) bytes
    TAKE IT BACK bytes . hmacSha256 (K, M)

DO IT LEARN IT WELL MARK(B: bytes, LABEL: string) bytes
    TALK TO THE HAND LABEL
    TAKE IT BACK B

IT'S SHOWTIME
    STAY HERE KEY, ERR = ioRead("key")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        STAY HERE MESSAGE, OTHER = ioRead("message")
        WHAT IF THIS IS A DREAM OTHER == NO CHANCE
            STAY HERE RESULT = bytes.hmacSha256(MARK(KEY, "first"), MARK(MESSAGE, "second"))
            STAY HERE _ = ioStdout(RESULT)
            STAY HERE _ = ioStdout(KEY)
            STAY HERE _ = ioStdout(MESSAGE)
"""

# RFC 4231 cases 1, 2 and 6, including a key longer than one SHA-256 block.
vectors = [
    (b"\x0b" * 20, b"Hi There",
     "b0344c61d8db38535ca8afceaf0bf12b881dc200c9833da726e9376c2e32cff7"),
    (b"Jefe", b"what do ya want for nothing?",
     "5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843"),
    (b"\xaa" * 131, b"Test Using Larger Than Block-Size Key - Hash Key First",
     "60e431591ee0b67f0d8a26aacbf5b77f8e0bc6213728c5140546040f0ee37f54"),
]
binary = bytes(range(256)) * 257
for size in (0, 1, 63, 64, 65, 256):
    key = binary[:size]
    for msg in (b"", binary[:65537]):
        vectors.append((key, msg, hmac.digest(key, msg, "sha256").hex()))

with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "main.arn"
    canonical = invoke(source, "fmt", "--stdout")
    assert "bytes.hmacSha256(K, M)" in canonical
    assert invoke(canonical, "fmt", "--stdout") == canonical
    c = invoke(source, "emit-c")
    assert "CCHmac(" in c and "kCCHmacAlgSHA256" in c
    assert "CCHmac(" not in invoke(source.replace("hmacSha256", "concat"), "emit-c")
    exe = path.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-O1", "-DARNIE_ARC_STATS",
                    "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "-x", "c", "-", "-o", exe], input=c, text=True, check=True)
    for key, message, tag in vectors:
        (path.parent / "key").write_bytes(key)
        (path.parent / "message").write_bytes(message)
        p = subprocess.run([exe], cwd=tmp, capture_output=True, timeout=10)
        assert p.returncode == 0 and b"live=0 live_bytes=0 " in p.stderr, p.stderr
        assert p.stdout == b"first\nsecond\n" + bytes.fromhex(tag) + key + message

    prefix = "IT'S SHOWTIME\n    STAY HERE _ = "
    for args, bad in [('("Jefe", bytes.encode("Hi There"))', '"Jefe"'),
                      ('(bytes.encode("Jefe"), "Hi There")', '"Hi There"')]:
        code = prefix + "bytes.hmacSha256" + args + "\n"
        invoke(code, "check", error="E010: expected bytes")
        err = json.loads(invoke(code, "check", "--json", error="E010"))
        assert err["version"] == 2 and code[err["start"]:err["end"]] == bad
    for expr, error in [
        ("bytes.hmacSha256()", "E021: missing built-in argument"),
        ('bytes.hmacSha256(bytes.encode("Jefe"))', "E021"),
        ('bytes.hmacSha256(bytes.encode("Jefe"), bytes.encode("Hi There"), 1)', "E021"),
        ("bytes.HmacSha256()", "E004"),
        ("string.hmacSha256()", "E019"),
    ]:
        invoke(prefix + expr + "\n", "check", error=error)
    invoke("""IT'S SHOWTIME
    STAY HERE B, ERR = ioRead("key")
    STAY HERE _ = bytes.hmacSha256(B, bytes.encode("Hi There"))
""", "check", error="E010: check that the error is NO CHANCE")
