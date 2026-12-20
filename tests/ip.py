"""Check packed addresses, prefix widths and canonical rendering."""
from pathlib import Path
import subprocess
import sys
import tempfile


def invoke(command, source, error=None):
    path.write_text(source)
    p = subprocess.run([sys.argv[1], *command, path], capture_output=True, text=True)
    if error:
        assert p.returncode == 1 and error in p.stderr, p
    else:
        assert p.returncode == 0 and not p.stderr, p
    return p.stdout


with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "main.arn"
    source = """DO IT LEARN IT WELL MARK(N: int, B: bytes) bytes
    TALK TO THE HAND N
    TAKE IT BACK B

LEARN IT WELL MATCH(P: bytes, A: bytes) bool
    STAY HERE V = bytes . ipContains (P, A)
    WHAT IF THIS IS A DREAM V != NO CHANCE
        TAKE IT BACK V
    TAKE IT BACK NEGATIVE

IT'S SHOWTIME
    STAY HERE A = bytes.encode("abcd")
    STAY HERE P = bytes.concat(A, bytes.fromInt(32))
    STAY HERE R = bytes.ipContains(MARK(1, P), MARK(2, A))
    WHAT IF THIS IS A DREAM R != NO CHANCE
        TALK TO THE HAND R
    TALK TO THE HAND bytes.ipContains(A, A) == NO CHANCE
    TALK TO THE HAND bytes.ipContains(P, P) == NO CHANCE
    TALK TO THE HAND string.formatIP(P) == NO CHANCE
    TALK TO THE HAND string.formatCIDR(bytes.concat(A, bytes.fromInt(33))) == NO CHANCE
"""
    expected = [1, 2] + ["AFFIRMATIVE"] * 5
    for i, (raw, canon) in enumerate([
        ("0.0.0.0", "0.0.0.0"), ("255.255.255.255", "255.255.255.255"),
        ("::", "::"), ("0:0:0:0:0:0:0:1", "::1"), ("ABCD:0:0:2:0:0:3:4", "abcd::2:0:0:3:4"),
        ("::ffff:c000:201", "::ffff:192.0.2.1"), ("::192.0.2.1", "::c000:201"),
        ("1:2:3:4:5:6:0:8", "1:2:3:4:5:6:0:8"), ("AB::", "ab::"),
    ]):
        source += f"""    STAY HERE B{i} = bytes.parseIP("{raw}")
    WHAT IF THIS IS A DREAM B{i} != NO CHANCE
        STAY HERE T{i} = string.formatIP(B{i})
        WHAT IF THIS IS A DREAM T{i} != NO CHANCE
            TALK TO THE HAND T{i}
            STAY HERE X{i} = bytes.parseIP(T{i})
            WHAT IF THIS IS A DREAM X{i} != NO CHANCE
                TALK TO THE HAND X{i} == B{i}
"""
        expected.extend([canon, "AFFIRMATIVE"])
    for i, (prefix, ip, match) in enumerate([
        ("1.2.3.4/0", "255.0.1.2", True), ("::/0", "ffff::1", True),
        ("::/0", "1.2.3.4", False), ("0.0.0.0/0", "::ffff:1.2.3.4", False),
        ("192.0.2.191/25", "192.0.2.128", True), ("192.0.2.191/25", "192.0.2.127", False),
        ("1.2.3.4/32", "1.2.3.4", True), ("1.2.3.4/32", "1.2.3.5", False),
        ("::1/128", "::1", True), ("::1/128", "::", False),
        ("::ffff:192.0.2.9/120", "::ffff:192.0.2.1", True),
        ("2001:db8::1/65", "2001:db8::8000:0:0:0", False),
    ]):
        source += f"""    STAY HERE N{i} = bytes.parseCIDR("{prefix}")
    STAY HERE I{i} = bytes.parseIP("{ip}")
    WHAT IF THIS IS A DREAM N{i} != NO CHANCE
        WHAT IF THIS IS A DREAM I{i} != NO CHANCE
            TALK TO THE HAND MATCH(N{i}, I{i})
            STAY HERE S{i} = string.formatCIDR(N{i})
            WHAT IF THIS IS A DREAM S{i} != NO CHANCE
                TALK TO THE HAND S{i}
"""
        expected.extend(["AFFIRMATIVE" if match else "NEGATIVE", prefix])
    for op, bad in [
        ("parseIP", ["", "1.2.3", "256.1.2.3", "01.2.3.4", "1.2.3.4/0", "1::2::3", ":::",
                     "::ffff:1.02.3.4", "fe80::1%en0", "[::1]", "::1 ", "12345::", "00001::", "::00000", "1:2:3:4:5:6:7:8:9"]),
        ("parseCIDR", ["::/129", "1.2.3.4/33", "::/-1", "::/01", "::/", "::", "::/0/0", "::/99999999999"]),
    ]:
        for value in bad:
            source += f'    TALK TO THE HAND bytes.{op}("{value}") == NO CHANCE\n'
            expected.append("AFFIRMATIVE")
    canonical = invoke(["fmt", "--stdout"], source)
    assert invoke(["fmt", "--stdout"], canonical) == canonical
    c = invoke(["emit-c"], canonical)
    exe = path.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-O1", "-DARNIE_ARC_STATS",
                    "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "-x", "c", "-", "-o", exe], input=c, text=True, check=True)
    p = subprocess.run([exe], capture_output=True, text=True, timeout=10)
    assert p.returncode == 0 and p.stdout.splitlines() == list(map(str, expected)), p
    assert "live=0 live_bytes=0 " in p.stderr, p
    for binding, error in [
        ("_ = bytes.parseIP(B)", "E010"),
        ("_ = bytes.parseCIDR(0)", "E010"),
        ('_ = bytes.ipContains(B, "")', "E010"),
        ("_ = bytes.ipContains(B)", "E021"),
        ('_ = string.formatCIDR("")', "E010"),
        ('_ = string.formatIP(bytes.parseIP("::"))', "E010"),
    ]:
        invoke(["check"], f"""IT'S SHOWTIME
    STAY HERE B = bytes.encode("")
    STAY HERE {binding}
""", error)
    example = Path("examples/ip/network.arn").read_text()
    assert invoke(["fmt", "--stdout"], example) == example
    assert invoke(["run"], example) == Path("tests/output/network.txt").read_text()
