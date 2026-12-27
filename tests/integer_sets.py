"""Measure managed allocations separately from table growth in native sets."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def invoke(command, *args):
    p = subprocess.run([sys.argv[1], command, source, *args], capture_output=True)
    assert p.returncode == 0 and not p.stderr, p
    return p.stdout


def execute(program, expected):
    source.write_text(program)
    source.write_bytes(invoke("fmt", "--stdout"))
    invoke("fmt", "--check")
    code = invoke("emit-c")
    assert code == invoke("emit-c")
    exe = source.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-DARNIE_ARC_STATS", "-DARNIE_MAP_STATS",
                    "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "-x", "c", "-", "-o", exe], input=code, check=True)
    p = subprocess.run([exe], capture_output=True, text=True, check=True)
    assert p.stdout.splitlines() == expected, p
    stats = re.fullmatch(r"ARC allocations=(\d+) live=0 live_bytes=0 retains=\d+ releases=\d+\n"
                         r"growths=\d+ probes=\d+ max_probe=(\d+)\n", p.stderr)
    assert stats, p
    return tuple(map(int, stats.groups()))


# 0, 3, 50, 69 and 73 all start at bucket zero with 8 or 16 buckets.
numbers = """DO IT LEARN IT WELL KEY(K: int) int
    TALK TO THE HAND K
    TAKE IT BACK K

LEARN IT WELL MERGE(A: {int}, B: {int}) {int}
    TAKE IT BACK set.union(A, B)

IT'S SHOWTIME
    STAY HERE EMPTY: {int} = {}
    LIQUID METAL A = {KEY(0), KEY(3), KEY(0), 50, 69, -9223372036854775808, 9223372036854775807}
    TALK TO THE HAND set.contains(A, 69)
    TALK TO THE HAND set.contains(A, 73)
    TALK TO THE HAND set.contains(A, -9223372036854775808)
    TALK TO THE HAND set.contains(A, 9223372036854775807)
    STAY HERE OLD = A
    A = set.delete(set.add(A, 0), 73)
    A = set.add(set.delete(A, 3), 3)
    A = MERGE(EMPTY, A)
    STAY HERE BOTH = set.intersection(A, {3, 0, 69})
    TALK TO THE HAND set.contains(BOTH, 3)
    TALK TO THE HAND set.length(set.intersection(EMPTY, A))
    TALK TO THE HAND set.length(set.intersection(A, {}))
    TALK TO THE HAND set.length(set.difference(EMPTY, A))
    TALK TO THE HAND set.length(set.difference(A, {}))
    TALK TO THE HAND set.length(MERGE(A, {}))
    REPEAT X in MERGE(BOTH, set.difference(A, BOTH))
        TALK TO THE HAND X
    REPEAT X in OLD
        TALK TO THE HAND X
"""
flags = """IT'S SHOWTIME
    STAY HERE EMPTY: {bool} = {}
    STAY HERE F = set.add(EMPTY, NEGATIVE)
    STAY HERE S = set.union(EMPTY, {AFFIRMATIVE, NEGATIVE, AFFIRMATIVE})
    STAY HERE D = set.difference(S, F)
    TALK TO THE HAND set.contains(D, NEGATIVE)
    TALK TO THE HAND set.contains(D, AFFIRMATIVE)
    TALK TO THE HAND set.contains(set.delete(D, AFFIRMATIVE), AFFIRMATIVE)
    TALK TO THE HAND set.contains(set.intersection(S, F), NEGATIVE)
    REPEAT X in set.add(set.delete(S, AFFIRMATIVE), AFFIRMATIVE)
        TALK TO THE HAND X
    REPEAT X in S
        TALK TO THE HAND X
"""
buffers = """IT'S SHOWTIME
    STAY HERE S = {"a", "i", "q", "a"}
    STAY HERE B = {bytes.fromInt(0), bytes.fromInt(255)}
    TALK TO THE HAND set.contains(set.delete(S, "i"), "q")
    TALK TO THE HAND set.contains(set.add(S, "i"), "b")
    TALK TO THE HAND set.contains(set.delete(B, bytes.fromInt(255)), bytes.fromInt(0))
    TALK TO THE HAND set.contains(set.add(B, bytes.fromInt(0)), bytes.fromInt(1))
"""

with tempfile.TemporaryDirectory() as directory:
    source = Path(directory) / "members.arn"
    yes, no = "AFFIRMATIVE", "NEGATIVE"
    bounds = [str(-2**63), str(2**63-1)]
    ints, longest = execute(numbers, ["0", "3", "0", yes, no, yes, yes, yes,
                                     "0", "0", "0", "6", "6", "0", "69", "3", "50",
                                     *bounds, "0", "3", "50", "69", *bounds])
    bools, _ = execute(flags, [no, yes, no, yes, no, yes, yes, no])
    execute(buffers, [yes, no, yes, no])
    for statement in ("set.add({1}, NEGATIVE)", "set.contains({NEGATIVE}, 0)",
                      "set.delete({1}, AFFIRMATIVE)", "set.union({1}, {NEGATIVE})"):
        source.write_text(f"IT'S SHOWTIME\n    STAY HERE _ = {statement}\n")
        p = subprocess.run([sys.argv[1], "emit-c", source], capture_output=True)
        assert p.returncode == 1 and b"E010" in p.stderr and not p.stdout, p
    print("managed allocations: int", ints, "bool", bools, "longest integer probe", longest)
    assert ints == bools == 0
    assert longest >= 5
