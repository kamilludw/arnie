"""Exercise native password records with public synthetic data only."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def invoke(code, command, *flags, error=None):
    path.write_text(code)
    p = subprocess.run([sys.argv[1], command, path, *flags], text=True, capture_output=True)
    if error:
        assert "fixture" not in p.stderr
        assert p.returncode == 1 and not p.stdout and error in p.stderr
        return p.stderr
    assert p.returncode == 0 and not p.stderr, command
    return p.stdout


source = """\
DO IT LEARN IT WELL MARK(B: bytes, LABEL: string) bytes
    TALK TO THE HAND LABEL
    TAKE IT BACK B

DO IT LEARN IT WELL COST(N: int) int
    TALK TO THE HAND "cost"
    TAKE IT BACK N

LEARN IT WELL CHECK(P: bytes, R: bytes) bool?
    TAKE IT BACK bytes . passwordVerify (P, R)

IT'S SHOWTIME
    STAY HERE P, ERR = ioRead("input")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        STAY HERE R, OTHER = ioRead("reference")
        WHAT IF THIS IS A DREAM OTHER == NO CHANCE
            STAY HERE C, ISSUE = ioRead("cost")
            WHAT IF THIS IS A DREAM ISSUE == NO CHANCE
                STAY HERE N = bytes.readBE(C, 0, 8)
                WHAT IF THIS IS A DREAM N != NO CHANCE
                    STAY HERE H = bytes . passwordHash (MARK(P, "first"), COST(N))
                    WHAT IF THIS IS A DREAM H != NO CHANCE
                        STAY HERE SAVED = ioWrite("output", H)
                        TALK TO THE HAND SAVED == NO CHANCE
                    I GUESS NOT
                        TALK TO THE HAND "absent"
                    STAY HERE OK = bytes.passwordVerify(MARK(P, "second"), MARK(R, "record"))
                    WHAT IF THIS IS A DREAM OK != NO CHANCE
                        TALK TO THE HAND OK
                    I GUESS NOT
                        TALK TO THE HAND "absent"
"""


def reference(data, rounds, salt):
    return (b"AP01" + rounds.to_bytes(4, "big") + salt +
            hashlib.pbkdf2_hmac("sha256", data, salt, rounds, 32))


def compile_native(code):
    subprocess.run(["cc", "-std=c17", "-O2", "-DARNIE_ARC_STATS",
                    "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "-x", "c", "-", "-o", exe], input=code, text=True, check=True)


def run(data, rounds, record, saved, verdict):
    (root / "input").write_bytes(data)
    (root / "reference").write_bytes(record)
    (root / "cost").write_bytes(rounds.to_bytes(8, "big"))
    output = root / "output"
    output.unlink(missing_ok=True)
    p = subprocess.run([exe], cwd=root, capture_output=True, timeout=10)
    assert p.returncode == 0 and p.stderr.startswith(b"ARC allocations=")
    assert b"live=0 live_bytes=0 " in p.stderr and p.stderr.count(b"\n") == 1
    expected = "AFFIRMATIVE" if saved else "absent"
    assert p.stdout == f"first\ncost\n{expected}\nsecond\nrecord\n{verdict}\n".encode()
    assert output.exists() == saved
    if saved:
        raw = output.read_bytes()
        assert len(raw) == 56 and raw == reference(data, rounds, raw[8:24])
        return raw[8:24]


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    path = root / "main.arn"
    exe = root / "main"
    canonical = invoke(source, "fmt", "--stdout")
    assert "bytes.passwordVerify(P, R)" in canonical
    assert invoke(canonical, "fmt", "--stdout") == canonical
    c = invoke(source, "emit-c")
    assert "CCKeyDerivationPBKDF" not in invoke("IT'S SHOWTIME\n    TALK TO THE HAND 1\n", "emit-c")
    compile_native(c)
    symbols = subprocess.check_output(["nm", "-u", exe], text=True)
    for symbol in ("_CCKeyDerivationPBKDF", "_getentropy", "_timingsafe_bcmp"):
        assert symbol in symbols

    low, high = 600000, 1000000
    salt = bytes(range(16))
    data = b"fixture\0\xff"
    record = reference(data, low, salt)
    first = run(data, low, record, True, "AFFIRMATIVE")
    assert run(data, low, record, True, "AFFIRMATIVE") != first
    for value in (b"\0", bytes(range(256)) * 4):
        run(value, high, reference(value, high, salt), True, "AFFIRMATIVE")
    run(data[:-1], 0, record, False, "NEGATIVE")
    run(data, 0, record[:-1] + bytes([record[-1] ^ 1]), False, "NEGATIVE")
    for value in (b"", b"a" * 1025):
        run(value, low, record, False, "absent")
    for bad in (b"", b"AP02" + record[4:], record[:-1], record + b"\0"):
        run(data, 2**63 - 1, bad, False, "absent")
    for rounds in (0, low - 1, high + 1, 2**32 - 1, 2**32 + low):
        bad = record[:4] + min(rounds, 2**32 - 1).to_bytes(4, "big") + record[8:]
        run(data, rounds, bad, False, "absent")

    # Force platform failure inside the generated translation unit only.
    for call, expected in [("getentropy", "AFFIRMATIVE"), ("CCKeyDerivationPBKDF", "absent")]:
        at = c.rindex("\n", 0, c.index(call + "("))
        compile_native(c[:at] + f"\n#define {call}(...) (-1)" + c[at:])
        run(data, low, record, False, expected)

    # Invalid costs must fail before calling any expensive platform operation.
    at = c.rindex("\n", 0, c.index("CCKeyDerivationPBKDF("))
    compile_native(c[:at] + "\n#define CCKeyDerivationPBKDF(...) (abort(), -1)" + c[at:])
    run(data, high + 1, b"AP01" + b"\xff" * 4 + record[8:], False, "absent")

    prefix = "IT'S SHOWTIME\n    STAY HERE _ = "
    assert invoke("""IT'S SHOWTIME
    TALK TO THE HAND bytes.passwordHash(bytes.encode("x"), -1) == NO CHANCE
""", "run") == "AFFIRMATIVE\n"
    for expr in ['bytes.passwordHash("fixture", 600000)', 'bytes.passwordHash(bytes.encode("x"), "fixture")',
                 'bytes.passwordVerify("fixture", bytes.encode("x"))',
                 'bytes.passwordVerify(bytes.encode("x"), "fixture")']:
        code = prefix + expr + "\n"
        err = json.loads(invoke(code, "check", "--json", error="E010"))
        assert err["version"] == 2 and code[err["start"]:err["end"]] == '"fixture"'
    for expr, error in [("bytes.passwordHash()", "E021"), ('bytes.passwordVerify(bytes.encode("x"))', "E021"),
                        ('bytes.passwordHash(bytes.encode("x"), 1, 2)', "E021"),
                        ("bytes.PasswordHash()", "E004"), ("string.passwordVerify()", "E004")]:
        invoke(prefix + expr + "\n", "check", error=error)
    invoke("""LEARN IT WELL HASH(P: bytes) bytes?
    TAKE IT BACK bytes.passwordHash(P, 600000)

IT'S SHOWTIME
    TALK TO THE HAND 1
""", "check", error="E018")
    invoke("""IT'S SHOWTIME
    STAY HERE P, ERR = ioRead("input")
    STAY HERE _ = bytes.passwordHash(P, 600000)
""", "check", error="E010: check that the error is NO CHANCE")
