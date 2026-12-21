"""Check optimized native bit operations against fixed-width binary strings."""
from pathlib import Path
import random
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
program = """LEARN IT WELL TURN(X: int, K: int) int
    TAKE IT BACK int.rotateLeft(X, K)

DO IT LEARN IT WELL TRACE(X: int) int
    TALK TO THE HAND X
    TAKE IT BACK X

DO IT LEARN IT WELL SHOW(X: int, K: int) void
    TALK TO THE HAND int.onesCount(X)
    TALK TO THE HAND int.leadingZeros(X)
    TALK TO THE HAND int.trailingZeros(X)
    TALK TO THE HAND TURN(X, K)
    TAKE IT BACK

IT'S SHOWTIME
    TALK TO THE HAND int.rotateLeft(TRACE(3),TRACE(2))
    TALK TO THE HAND int.onesCount(TRACE(-1))
"""
expected = [3, 2, 12, -1, 64]
low = -(2**63)
high = 2**63 - 1
pairs = [(x, k) for x in [0, -1, 1, low, high, -13]
         for k in [low, low+1, -128, -65, -64, -1, 0, 1, 63, 64, 65, 128, high]]
pairs += [(2**i, 63-i) for i in range(63)] + [(low, 1)]
rng = random.Random(901)
pairs += [(rng.randint(low, high), rng.randint(low, high)) for _ in range(128)]
for x, k in pairs:
    program += f"    SHOW({x}, {k})\n"
    bits = format(x % 2**64, "064b")
    cut = k % 64
    rotated = bits[cut:] + bits[:cut]
    expected.extend([bits.count("1"), 64-len(bits.lstrip("0")), 64-len(bits.rstrip("0")),
                     int(rotated, 2) - int(rotated[0]) * 2**64])

with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "bits.arn"
    executable = path.with_suffix("")
    path.write_text(program)
    path.write_bytes(subprocess.check_output([compiler, "fmt", path, "--stdout"]))
    subprocess.run([compiler, "fmt", path, "--check"], check=True)
    c = subprocess.check_output([compiler, "emit-c", path])
    subprocess.run(["cc", "-std=c17", "-O2", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", "-x", "c", "-", "-o", executable],
                   input=c, check=True)
    run = subprocess.run([executable], capture_output=True, check=True)
    assert run.stdout == "".join(f"{v}\n" for v in expected).encode() and not run.stderr, run
    for call, message in [
        ('onesCount("x")', "E010: expected int"),
        ("leadingZeros(1.5)", "E010: expected int"),
        ("trailingZeros(AFFIRMATIVE)", "E010: expected int"),
        ('rotateLeft("", 1)', "E010: expected int"),
        ("rotateLeft(1, 2.0)", "E010: expected int"),
        ('onesCount(int.parse("1"))', "E010: check against NO CHANCE"),
        ("rotateLeft(1)", "E021: missing built-in argument"),
        ("onesCount(1, 2)", "E021: expected"),
        ("rotateLeft(1, 1 / 0)", "E012: division by zero"),
    ]:
        path.write_text(f"IT'S SHOWTIME\n    TALK TO THE HAND int.{call}\n")
        bad = subprocess.run([compiler, "check", path], capture_output=True)
        assert bad.returncode == 1 and message.encode() in bad.stderr, (call, bad)
