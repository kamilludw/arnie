"""Exercise shared record fields under pthreads and counted inline execution."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
tables = """WHAT'S IN THIS ROW
    M: {string: int}
    S: {string}

LEARN IT WELL EXTEND(P: [ROW], K: string, V: int) int
    STAY HERE M = map.put(P[0].M, K, V)
    STAY HERE S = set.add(P[0].S, K)
    STAY HERE FOUND = M[K]
    WHAT IF THIS IS A DREAM FOUND != NO CHANCE
        WHAT IF THIS IS A DREAM set.contains(S, K)
            TAKE IT BACK FOUND
    TAKE IT BACK -1

IT'S SHOWTIME
    STAY HERE P = [ROW(M = {"a": 0}, S = {"a"})]
    HE HAD TO SPLIT
        STAY HERE A = EXTEND(P, "b", 11)
        STAY HERE B = EXTEND(P, "c", 22)
    TALK TO THE HAND A
    TALK TO THE HAND B
    TALK TO THE HAND map.length(P[0].M)
    TALK TO THE HAND set.length(P[0].S)
"""

with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "main.arn"
    exe = path.with_suffix("")

    def check(program, expected, flag, counters):
        path.write_text(program)
        path.write_bytes(subprocess.check_output([compiler, "fmt", path, "--stdout"]))
        subprocess.run([compiler, "fmt", path, "--check"], check=True)
        code = subprocess.check_output([compiler, "emit-c", path])
        for mode in ["thread", "inline"]:
            flags = [] if mode == "thread" else [
                "-DARNIE_DETERMINISTIC", "-DARNIE_ARC_STATS", flag]
            subprocess.run(["cc", "-std=c17", "-O2", "-pthread", *flags,
                            "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                            "-x", "c", "-", "-o", exe], input=code, check=True)
            p = subprocess.run([exe], env=dict(os.environ, ARNIE_TASK_TRACE="1"),
                               capture_output=True, text=True, check=True)
            assert p.stdout.splitlines() == expected, p
            assert p.stderr.count(f" call {mode}\n") == 2, p
            if mode == "inline":
                assert " live=0 live_bytes=0 " in p.stderr, p
                assert counters in p.stderr.splitlines(), p

    # Two initial inserts, then each child must rebuild both one-key indexes.
    # All keys have distinct buckets. A reused table skips a probe for "a".
    check(tables, ["11", "22", "1", "1"], "-DARNIE_MAP_STATS",
          "growths=2 probes=20 max_probe=1")

    source = Path("examples/tasks/extend.arn").read_text()
    for size in [2, 3]:
        program = source.replace("[1, 2]", str(list(range(1, size + 1))))
        program = program.replace("NEXT[2]", f"NEXT[{size}]")
        check(program, ["11", "22", str(size), "2"], "-DARNIE_LIST_STATS",
              f"LIST copied_bytes={16*size} capacity_changes=5")

    path.write_text(source.replace("XS, X)", 'XS, "wrong")'))
    p = subprocess.run([compiler, "check", path], capture_output=True, text=True)
    assert p.returncode == 1 and "E010: wrong element type" in p.stderr, p
