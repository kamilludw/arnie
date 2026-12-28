"""Native searchFrom offsets, diagnostics, argument order and ownership."""
from pathlib import Path
import subprocess
import sys
import tempfile


def invoke(*args, error=None):
    p = subprocess.run([sys.argv[1], *args], capture_output=True)
    if error:
        assert p.returncode == 1 and error.encode() in p.stderr and not p.stdout, p
    else:
        assert p.returncode == 0 and not p.stderr, p
    return p.stdout


program = """LEARN IT WELL FIND(B: bytes, Q: bytes, FROM: int) int?
    TAKE IT BACK bytes . searchFrom ( B, Q, FROM )

DO IT LEARN IT WELL TRACE(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

IT'S SHOWTIME
    STAY HERE POS = bytes.searchFrom(bytes.concat(bytes.fromInt(TRACE(255)), bytes.fromInt(0)), bytes.fromInt(TRACE(0)), TRACE(1))
    WHAT IF THIS IS A DREAM POS != NO CHANCE
        TALK TO THE HAND POS
"""
expected = ["255", "0", "1", "1"]


def encoded(text):
    if isinstance(text, bytes):
        return f"bytes.fromInt({text[0]})", text
    return 'bytes.encode("' + text.replace("\0", r"\0") + '")', text.encode()


for i, (source, needle) in enumerate([
    ("", ""), ("", "x"), ("a", ""), ("a", "aa"), ("aba", "a"), ("ababa", "aba"),
    ("é猫é", "é"), ("🦋é", ""), ("éé", b"\xa9"), ("a\0a\0", "\0"), (b"\xff", b"\xff"),
    ("x" + "a"*33 + "b", "a"*15 + "b"), ("a"*40 + "b", "a"*16 + "b"),
]):
    b, data = encoded(source)
    q, pattern = encoded(needle)
    program += f"    STAY HERE B{i} = {b}\n    STAY HERE Q{i} = {q}\n"
    for j, start in enumerate([-(2**63), -1, *range(len(data) + 2), 2**63 - 1]):
        name = f"P{i}_{j}"
        program += f"""    STAY HERE {name} = FIND(B{i}, Q{i}, {start})
    WHAT IF THIS IS A DREAM {name} != NO CHANCE
        TALK TO THE HAND {name}
    I GUESS NOT
        TALK TO THE HAND -1
"""
        expected.append(str(data.find(pattern, start) if 0 <= start <= len(data) else -1))

with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "main.arn"
    path.write_text(program)
    path.write_bytes(invoke("fmt", path, "--stdout"))
    invoke("fmt", path, "--check")
    assert invoke("fmt", path, "--stdout") == path.read_bytes()
    code = invoke("emit-c", path)
    assert code == invoke("emit-c", path)
    exe = path.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-fsanitize=address,undefined", "-DARNIE_ARC_STATS",
                    "-fno-sanitize-recover=all", "-x", "c", "-", "-o", exe],
                   input=code, check=True)
    p = subprocess.run([exe], capture_output=True, check=True)
    assert p.stdout.decode().splitlines() == expected, p
    assert b" live=0 live_bytes=0 " in p.stderr, p

    for args, error in [
        ('"a", B, 0', "E010: expected bytes"), ('B, 0, 0', "E010: expected bytes"),
        ('B, B, B', "E010: expected int"), ('B, B, int.parse("0")', "E010: check against NO CHANCE"),
        ('B, B', "E021: missing built-in argument"), ('B, B,', "E021: missing built-in argument"),
        ('B, B, UNKNOWN', "E007: unknown local"),
        ('B, B, 0, 1', "E021: expected ')' after built-in arguments"),
    ]:
        path.write_text(f"""IT'S SHOWTIME
    STAY HERE B = bytes.encode("abc")
    STAY HERE _ = bytes.searchFrom({args})
""")
        invoke("check", path, error=error)

    path.write_text("""IT'S SHOWTIME
    STAY HERE B = bytes.encode("abc")
    TALK TO THE HAND bytes.searchFrom(B, B, 0) + 1
""")
    invoke("check", path, error="E010: check against NO CHANCE")
