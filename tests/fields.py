"""Compare unaligned integer fields with Python wire bytes."""
from pathlib import Path
import subprocess
import sys
import tempfile


def invoke(args, source, error=None):
    path.write_text(source)
    p = subprocess.run([sys.argv[1], *args, path], capture_output=True, text=True)
    if error:
        assert p.returncode == 1 and error in p.stderr, p
    else:
        assert p.returncode == 0 and not p.stderr, p
    return p.stdout


with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "main.arn"
    source = """DO IT LEARN IT WELL MARK(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

DO IT LEARN IT WELL DATA() bytes
    TALK TO THE HAND 0
    TAKE IT BACK bytes.encode("0123456789")

IT'S SHOWTIME
    STAY HERE B = DATA()
    STAY HERE A = bytes . writeLE (DATA(), MARK(1), MARK(2), MARK(3))
    WHAT IF THIS IS A DREAM A != NO CHANCE
        TALK TO THE HAND bytes.at(A, 1)
"""
    expected = [0, 0, 1, 2, 3, 3]
    maximum = 2**63 - 1
    for suffix, order in [("LE", "little"), ("BE", "big")]:
        read, write = "bytes.read" + suffix, "bytes.write" + suffix
        for width in range(1, 9):
            limit = min(maximum, 256**width - 1)
            for value in [0, limit, int.from_bytes(bytes(range(1, width+1)), "big")]:
                key = f"{suffix}_{width}_{value}"
                source += f"""    STAY HERE W{key} = {write}(B, 1, {width}, {value})
    WHAT IF THIS IS A DREAM W{key} != NO CHANCE
        STAY HERE R{key} = {read}(W{key}, 1, {width})
        WHAT IF THIS IS A DREAM R{key} != NO CHANCE
            TALK TO THE HAND R{key}
"""
                expected.append(value)
                for i in range(10):
                    source += f"        TALK TO THE HAND bytes.at(W{key}, {i})\n"
                expected.extend(b"0" + value.to_bytes(width, order) + b"0123456789"[width+1:])
        for offset, width in [(-1, 1), (maximum, 2), (9, 2), (10, 1),
                              (0, 0), (0, -1), (0, 9), (1, maximum)]:
            source += f"""    TALK TO THE HAND {read}(B, {offset}, {width}) == NO CHANCE
    TALK TO THE HAND {write}(B, {offset}, {width}, 0) == NO CHANCE
"""
            expected.extend(["AFFIRMATIVE"]*2)
        for width, value in [(8, -1), (1, 256), (4, 4294967296)]:
            source += f"    TALK TO THE HAND {write}(B, 0, {width}, {value}) == NO CHANCE\n"
            expected.append("AFFIRMATIVE")
        source += f"""    STAY HERE HIGH_{suffix} = {write}(B, {7 if order == 'little' else 0}, 1, 128)
    WHAT IF THIS IS A DREAM HIGH_{suffix} != NO CHANCE
        TALK TO THE HAND {read}(HIGH_{suffix}, 0, 8) == NO CHANCE
"""
        expected.append("AFFIRMATIVE")
    source += '    TALK TO THE HAND B == bytes.encode("0123456789")\n'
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
    for call, code in [('readLE("", 0, 2)', "E010"), ('readBE(B, 0, B)', "E010"),
                       ('writeBE(B, B, 2, 1)', "E010"), ('writeLE(B, 1, 2, B)', "E010"),
                       ('readBE(B, 1, 2, 3)', "E021"), ('writeLE(B, 1, 2)', "E021")]:
        invoke(["check"], f"""IT'S SHOWTIME
    STAY HERE B = bytes.encode("")
    TALK TO THE HAND bytes.{call} == NO CHANCE
""", code)
