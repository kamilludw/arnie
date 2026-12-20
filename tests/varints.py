"""Check signed wire vectors, malformed fields and result bindings."""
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


def literal(data):
    result = 'bytes.encode("")'
    for byte in data:
        result = f"bytes.concat({result}, bytes.fromInt({byte}))"
    return result


vectors = {
    -2**63: "ff"*9 + "01", -2**63+1: "fd" + "ff"*8 + "01",
    -8193: "818001", -65: "8101", -64: "7f", -1: "01", 0: "00",
    1: "02", 63: "7e", 64: "8001", 8192: "808001",
    2**63-2: "fc" + "ff"*8 + "01", 2**63-1: "fe" + "ff"*8 + "01",
}
with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "main.arn"
    source = """DO IT LEARN IT WELL MARK(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

LEARN IT WELL CHECK(B: bytes) int
    STAY HERE V, _ = bytes.readVarint(B, 0)
    WHAT IF THIS IS A DREAM V != NO CHANCE
        TAKE IT BACK V
    TAKE IT BACK 0

IT'S SHOWTIME
    STAY HERE N, W = bytes . readVarint (bytes.writeVarint(MARK(7)), MARK(0))
    WHAT IF THIS IS A DREAM N != NO CHANCE
        TALK TO THE HAND N
        TALK TO THE HAND W
    TALK TO THE HAND CHECK(bytes.writeVarint(42))
"""
    expected = [7, 0, 7, 1, 42]
    for i, (value, wire) in enumerate(vectors.items()):
        data = bytes.fromhex(wire)
        source += f"""    STAY HERE B{i} = {literal(data)}
    TALK TO THE HAND bytes.writeVarint({value}) == B{i}
    STAY HERE P{i} = bytes.concat(bytes.fromInt(255), bytes.concat(B{i}, bytes.fromInt(128)))
    STAY HERE V{i}, L{i} = bytes.readVarint(P{i}, 1)
    WHAT IF THIS IS A DREAM V{i} != NO CHANCE
        TALK TO THE HAND V{i}
        TALK TO THE HAND L{i}
"""
        expected.extend(["AFFIRMATIVE", value, len(data)])
    invalid = [(b"x", n) for n in [-2**63, -1, 1, 2, 2**63-1]]
    invalid += [(b"\x80"*n, 0) for n in range(10)]
    invalid += [(b"\x81"*n + b"\0", 0) for n in range(1, 10)]
    invalid += [(b"\x80"*9 + bytes([n, 1]), 0) for n in [2, 127, 128, 129, 255]]
    for i, (data, offset) in enumerate(invalid):
        source += f"""    STAY HERE X{i}, Y{i} = bytes.readVarint({literal(data)}, {offset})
    TALK TO THE HAND X{i} == NO CHANCE
    TALK TO THE HAND Y{i}
"""
        expected.extend(["AFFIRMATIVE", 0])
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
        ('_ = bytes.writeVarint("")', "E010"),
        ('_ = bytes.writeVarint()', "E021"),
        ('_, _ = bytes.readVarint("", 0)', "E010"),
        ('_, _ = bytes.readVarint(B, B)', "E010"),
        ('_, _ = bytes.readVarint(B)', "E021"),
        ('_, _, _ = bytes.readVarint(B, 0)', "E021"),
        ('N, _ = bytes.readVarint(B, 0)\n    TALK TO THE HAND N', "E010"),
    ]:
        invoke(["check"], f"""IT'S SHOWTIME
    STAY HERE B = bytes.encode("")
    STAY HERE {binding}
""", error)
    example = Path("examples/binary/varints.arn").read_text()
    assert invoke(["fmt", "--stdout"], example) == example
    assert invoke(["run"], example) == Path("tests/output/varints.txt").read_text()
