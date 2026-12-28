"""Check deletion, union and the survivor work of emitted native C."""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def invoke(command, *args, status=0):
    p = subprocess.run([sys.argv[1], command, source, *args], capture_output=True)
    assert p.returncode == status and (not p.stderr or status), p
    return p


def exercise(program, expected, tasks=False):
    source.write_text(program)
    source.write_bytes(invoke("fmt", "--stdout").stdout)
    invoke("fmt", "--check")
    code = invoke("emit-c").stdout
    assert code == invoke("emit-c").stdout
    marker = b"size_t count = (size_t)m.length - (skip != 0);"
    assert code.count(marker) == 1
    exe = source.with_suffix("")
    for threaded in ([True, False] if tasks else [False]):
        flags = [] if threaded else ["-DARNIE_ARC_STATS"]
        probe = code if threaded else code.replace(marker, marker + b' fprintf(stderr,"rows=%zu\\n",count);')
        subprocess.run(["cc", "-std=c17", "-pthread", *flags, "-fsanitize=address,undefined",
                        "-fno-sanitize-recover=all", "-x", "c", "-", "-o", exe], input=probe, check=True)
        for _ in range(4 if threaded else 1):
            p = subprocess.run([exe], capture_output=True, text=True, timeout=15,
                               env=dict(os.environ, ARNIE_TASK_TRACE="1"))
            assert p.returncode == 0 and p.stdout.splitlines() == expected, p
            if tasks:
                assert p.stderr.count(" call thread\n" if threaded else " call inline\n") == 2, p
            if not threaded:
                assert re.search(r"ARC allocations=\d+ live=0 live_bytes=0 retains=\d+ releases=\d+\n$", p.stderr), p
    return sum(map(int, re.findall(r"rows=(\d+)\n", p.stderr)))


# These four keys start in the last bucket at capacity four.
collisions = """DO IT LEARN IT WELL MARK(S: string) string
    TALK TO THE HAND S
    TAKE IT BACK string.concat("", S)

IT'S SHOWTIME
    LIQUID METAL M = {MARK("b"): MARK("B"), "j": "J", "r": "R", "z": "Z"}
    M = map.delete(M, MARK("j"))
    M = map.delete(M, "j")
    TALK TO THE HAND M["z"] != NO CHANCE
    TALK TO THE HAND M["j"] == NO CHANCE
    M = map.delete(M, "b")
    M = map.put(M, "r", "new")
    STAY HERE OLD = M
    M = map.put(M, "b", "last")
    REPEAT K, V in OLD
        TALK TO THE HAND "{K}{V}"
    REPEAT K, V in M
        M = map.delete(M, K)
        TALK TO THE HAND "{K}{V}"
    M = map.delete(M, "absent")
    TALK TO THE HAND map.length(M)
    LIQUID METAL S = {0, 3, 50, 69, 73}
    S = set.delete(S, 3)
    S = set.delete(S, 0)
    TALK TO THE HAND set.contains(S, 73)
    TALK TO THE HAND S == {73, 50, 69}
    REPEAT I, X in S
        TALK TO THE HAND "{I} {X}"
    STAY HERE LEFT = set.difference(S, {69})
    STAY HERE BOTH = set.intersection(S, {73, 69})
    TALK TO THE HAND LEFT == {50, 73}
    TALK TO THE HAND BOTH == {73, 69}
    S = set.union(S, S)
    STAY HERE U = set.union({73, 3}, S)
    REPEAT X in U
        TALK TO THE HAND X
    S = set.add(set.delete(S, 50), set.length(S))
    REPEAT X in S
        TALK TO THE HAND X
    LIQUID METAL B = {bytes.fromInt(1), bytes.fromInt(2), bytes.fromInt(3)}
    B = set.delete(B, bytes.fromInt(2))
    B = set.union(B, {bytes.fromInt(3), bytes.fromInt(4)})
    TALK TO THE HAND set.contains(B, bytes.fromInt(2))
    TALK TO THE HAND set.length(B)
"""

tasks = """LEARN IT WELL CHANGE(INPUT: {string}, KEY: string) bool
    LIQUID METAL S = INPUT
    S = set.delete(S, KEY)
    S = set.union(S, {"y", "z"})
    TAKE IT BACK set.length(S) == 3 && set.contains(S, "z") && !set.contains(S, KEY)

IT'S SHOWTIME
    LIQUID METAL S = {string.concat("a", "b"), "drop", "x", "y"}
    S = set.delete(S, "drop")
    HE HAD TO SPLIT
        STAY HERE A = CHANGE(S, "ab")
        STAY HERE B = CHANGE(S, "x")
    REPEAT X in S
        TALK TO THE HAND X
    TALK TO THE HAND A
    TALK TO THE HAND B
"""

with tempfile.TemporaryDirectory() as folder:
    source = Path(folder) / "tables.arn"
    yes = "AFFIRMATIVE"
    exercise(collisions, ["b", "B", "j", yes, yes, "rnew", "zZ", "rnew", "zZ", "blast", "0",
                          yes, yes, "0 50", "1 69", "2 73", yes, yes, "73", "3", "50", "69",
                          "69", "73", "3", "NEGATIVE", "3"])
    exercise(tasks, ["ab", "x", "y", yes, yes], tasks=True)
    # Force repeated compaction with cached hashes, discard an extension,
    # then replace a value on a shorter snapshot that has holes.
    exercise("""IT'S SHOWTIME
    LIQUID METAL M: {string: string} = {}
    LIQUID METAL I = 0
    REPEAT I < 256
        M = map.put(M, "{I}", "v{I}")
        WHAT IF THIS IS A DREAM I >= 9
            M = map.delete(M, "{I - 9}")
        I += 1
    STAY HERE _ = map.put(M, "hidden", "suffix")
    TALK TO THE HAND M["hidden"] == NO CHANCE
    STAY HERE BEFORE = M
    M = map.put(M, "250", "changed")
    M = map.delete(M, "251")
    M = map.put(M, "251", "last")
    REPEAT K, V in M
        TALK TO THE HAND "{K} {V}"
    REPEAT X in BEFORE
        TALK TO THE HAND X
""", [yes] + [f"{i} " + ("changed" if i == 250 else f"v{i}") for i in range(247, 256) if i != 251]
             + ["251 last"] + [f"v{i}" for i in range(247, 256)])
    exercise("""DO IT LEARN IT WELL STOP() int
    TALK TO THE HAND "stopped"
    HASTA LA VISTA, BABY 0

IT'S SHOWTIME
    LIQUID METAL S = {string.concat("a", "b"), "c"}
    S = set.union(set.delete(S, "c"), {"{STOP()}"})
    TALK TO THE HAND set.length(S)
""", ["stopped"])
    for expr, error in [('map.delete({1: 2}, "x")', b"E010"), ('set.delete({1}, NEGATIVE)', b"E010"),
                        ('set.delete({1}, NEGATIVE, 2)', b"E010"),
                        ('set.union({1}, {"x"})', b"E010"), ('set.union({1})', b"E021"),
                        ('map.delete({1: 2}, MISSING)', b"E007")]:
        source.write_text(f"IT'S SHOWTIME\n    STAY HERE _ = {expr}\n")
        p = invoke("emit-c", status=1)
        assert error in p.stderr and not p.stdout, p
    costs = {}
    for kind, initial, add, update in [
            ("map", "{int: int}", "map.put(T, I, I)", "map.delete(T, I)"),
            ("set", "{int}", "set.add(T, I)", "set.delete(T, I)"),
            ("union", "{int}", "set.add(T, I)", "set.union(T, {I, I + 64})")]:
        for shared in (False, True):
            name = "map" if kind == "map" else "set"
            save = "STAY HERE OLD = T" if shared else ""
            read = f"TALK TO THE HAND {name}.length(OLD)" if shared else ""
            lengths = [str(64 + (i if kind == "union" else -i)) for i in range(48)]
            values = range(112) if kind == "union" else range(48, 64)
            costs[kind, shared] = exercise(f"""IT'S SHOWTIME
    LIQUID METAL T: {initial} = {{}}
    LIQUID METAL I = 0
    REPEAT I < 64
        T = {add}
        I += 1
    I = 0
    REPEAT I < 48
        {save}
        T = {update}
        {read}
        I += 1
    REPEAT X in T
        TALK TO THE HAND X
""", (lengths if shared else []) + list(map(str, values)))
    print(costs)
    for kind in ("map", "set", "union"):
        assert costs[kind, False] <= 16 and costs[kind, True] == (4200 if kind == "union" else 1896)
