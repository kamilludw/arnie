"""Validate record snapshots and count explicit list and heap copies."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def invoke(command, *args, status=0):
    p = subprocess.run([sys.argv[1], command, source, *args], capture_output=True)
    assert p.returncode == status and (status or not p.stderr), p
    return p


def execute(program, expected, tasks=False):
    source.write_text(program)
    source.write_bytes(invoke("fmt", "--stdout").stdout)
    invoke("fmt", "--check")
    code = invoke("emit-c").stdout
    assert code == invoke("emit-c").stdout
    exe = source.with_suffix("")
    for threaded in ([True, False] if tasks else [False]):
        flags = [] if threaded else ["-DARNIE_ARC_STATS", "-DARNIE_LIST_STATS"]
        subprocess.run(["cc", "-std=c17", "-pthread", *flags,
                        "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                        "-x", "c", "-", "-o", exe], input=code, check=True)
        for _ in range(5 if threaded else 1):
            p = subprocess.run([exe], capture_output=True, text=True,
                               env=dict(os.environ, ARNIE_TASK_TRACE="1"))
            assert p.returncode == 0 and p.stdout.splitlines() == expected, p
            if tasks:
                assert p.stderr.count(" call thread\n" if threaded else " call inline\n") == 2, p
            if not threaded:
                assert re.search(r"ARC allocations=\d+ live=0 live_bytes=0 retains=\d+ releases=\d+\n$", p.stderr), p
    return int(re.search(r"LIST copied_bytes=(\d+) ", p.stderr)[1])


row = """WHAT'S IN THIS ROW
    XS: [int]
    N: int

"""
words = """WHAT'S IN THIS WORDS
    XS: [string]
    OLD: [string]
    NOTE: string

"""
trace = """DO IT LEARN IT WELL TRACE(X: int) int
    TALK TO THE HAND X
    TAKE IT BACK X

"""
with tempfile.TemporaryDirectory() as folder:
    source = Path(folder) / "fields.arn"
    execute(words + """WHAT'S IN THIS BOX
    DATA: WORDS

IT'S SHOWTIME
    LIQUID METAL R = WORDS(XS = [string.concat("o", "ld")], OLD = [], NOTE = "")
    R = WORDS(R, OLD = R.XS, XS = list.put(R.XS, 0, "new"))
    TALK TO THE HAND R.OLD[0]
    R = WORDS(R, XS = list.put(R.XS, 0, string.concat("a", "b")), OLD = R.XS)
    TALK TO THE HAND R.OLD[0]
    R = WORDS(R, NOTE = R.XS[0], XS = list.put(R.XS, 0, string.concat("c", "d")))
    TALK TO THE HAND R.NOTE
    R = WORDS(R, XS = list.put(R.XS, 0, string.concat("e", "f")), NOTE = R.XS[0])
    TALK TO THE HAND R.NOTE
    R = WORDS(R, XS = list.put(R.XS, 0, "next"), NOTE = "was {R.XS[0]}")
    TALK TO THE HAND R.NOTE
    R = WORDS(R, NOTE = "was {R.XS[0]}", XS = list.put(R.XS, 0, "last"))
    TALK TO THE HAND R.NOTE
    R = WORDS(R, OLD = R.XS)
    R = WORDS(R, XS = list.put(R.XS, 0, "after"))
    TALK TO THE HAND R.OLD[0]
    LIQUID METAL B = BOX(DATA = R)
    B = BOX(B, DATA = WORDS(B.DATA, XS = list.put(B.DATA.XS, 0, "nested")))
    TALK TO THE HAND R.XS[0]
    TALK TO THE HAND B.DATA.XS[0]
    R = WORDS(R, OLD = list.put(R.XS, 0, "other"))
    TALK TO THE HAND R.XS[0]
    R = WORDS(R, XS = list.put(R.XS, 0, R.XS[0]))
    TALK TO THE HAND R.XS[0]
    R = WORDS(R, OLD = WORDS(R, XS = list.put(R.XS, 0, "hidden")).XS)
    TALK TO THE HAND R.XS[0]
""", ["old", "new", "ab", "cd", "was ef", "was next", "last", "after", "nested", "after", "after", "after"])
    execute(row + trace + """IT'S SHOWTIME
    LIQUID METAL R = ROW(XS = priority.new(1), N = 0)
    R = ROW(R, XS = priority.pop(R.XS))
    R = ROW(R, XS = priority.push(R.XS, TRACE(7), TRACE(1)), N = TRACE(2))
    R = ROW(R, XS = priority.push(R.XS, 9, 0))
    TALK TO THE HAND R.XS[2]
    R = ROW(R, XS = priority.pop(R.XS), N = priority.length(R.XS))
    TALK TO THE HAND R.N
    TALK TO THE HAND priority.length(R.XS)
    R = ROW(R, XS = priority.push(priority.push(priority.new(2), 17, 0), 22, 1))
    R = ROW(R, XS = priority.pop(R.XS), N = R.XS[2])
    TALK TO THE HAND R.N
    TALK TO THE HAND R.XS[2]
    STAY HERE BEFORE = R
    R = ROW(R, XS = priority.push(R.XS, 11, -1))
    TALK TO THE HAND BEFORE.XS[2]
    TALK TO THE HAND R.XS[2]
    R = ROW(R, XS = priority.pop([]))
    TALK TO THE HAND priority.length(R.XS)
""", ["7", "1", "2", "7", "1", "0", "17", "22", "22", "11", "-1"])
    execute(row + """LEARN IT WELL CHANGE(INPUT: ROW, X: int) int
    LIQUID METAL R = INPUT
    R = ROW(R, XS = list.put(R.XS, 0, X))
    TAKE IT BACK R.XS[0] + INPUT.XS[0]

IT'S SHOWTIME
    STAY HERE BASE = ROW(XS = [10], N = 0)
    HE HAD TO SPLIT
        STAY HERE A = CHANGE(BASE, 1)
        STAY HERE B = CHANGE(BASE, 2)
    TALK TO THE HAND BASE.XS[0]
    TALK TO THE HAND A
    TALK TO THE HAND B
""", ["10", "11", "12"], tasks=True)
    setup = "    LIQUID METAL R = ROW(XS = [1], N = 0)\n"
    for index in (-1, 1):
        call = f"list.put(R.XS, {index}, 3)"
        source.write_text(row + 'COME OVER AND FIND OUT "bounds"\n' + setup +
                          f"    R = ROW(R, XS = {call})\n")
        result, = json.loads(invoke("test", "--json", status=1).stdout)["tests"]
        assert not result["passed"] and result["message"] == "list range out of bounds", result
        assert source.read_text()[result["start"]:result["end"]] == call
    source.write_text(row + trace + "IT'S SHOWTIME\n" + setup +
                      "    R = ROW(R, XS = list.put(R.XS, TRACE(-1), TRACE(2)), N = TRACE(3))\n")
    failure = invoke("run", status=1)
    assert (failure.stdout, failure.stderr) == (b"-1\n2\n", b"line 11: list range out of bounds\n"), failure
    for fields, code in [("XS = list.put(R.XS, 0, NEGATIVE)", b"E010"),
                         ("XS = priority.push(R.XS, MISSING, 1)", b"E007"),
                         ("XS = priority.pop(R.XS), XS = []", b"E024")]:
        source.write_text(row + "IT'S SHOWTIME\n" + setup + f"    R = ROW(R, {fields})\n")
        assert code in invoke("check", status=1).stderr
    costs = {}
    costs["exit"] = execute(words + """DO IT LEARN IT WELL STOP() string
    TALK TO THE HAND "stopped"
    HASTA LA VISTA, BABY 0

IT'S SHOWTIME
    LIQUID METAL R = WORDS(XS = [string.concat("a", "b")], OLD = [], NOTE = "")
    R = WORDS(R, XS = list.put(R.XS, 0, string.concat("c", "d")), NOTE = STOP())
""", ["stopped"])
    for shared in (False, True):
        for heap in (False, True):
            initial = "priority.push(priority.new(2), 0, 0)" if heap else "list.fill(8, 0)"
            update = """R = ROW(R, XS = priority.pop(R.XS))
        R = ROW(R, XS = priority.push(R.XS, I, I), N = R.N + 1)""" if heap else (
                "R = ROW(R, XS = list.put(R.XS, 7, I), N = R.N + 1)")
            index = 2 if heap else 7
            save = "STAY HERE OLD = R" if shared else ""
            check = f"TALK TO THE HAND OLD.XS[{index}]" if shared else ""
            costs[heap, shared] = execute(row + f"""IT'S SHOWTIME
    LIQUID METAL R = ROW(XS = {initial}, N = 0)
    LIQUID METAL I = 1
    REPEAT I <= 32
        {save}
        {update}
        {check}
        I += 1
    TALK TO THE HAND R.XS[{index}] + R.N
""", (list(map(str, range(32))) if shared else []) + ["64"])
    costs["constructor"] = execute(row + """IT'S SHOWTIME
    LIQUID METAL R = ROW(XS = list.fill(32, 0), N = 0)
    REPEAT R.N < 32
        R = ROW(XS = list.put(R.XS, R.N, 1), N = R.N + 1)
    TALK TO THE HAND R.XS[0] + R.XS[31] + R.N
    R = ROW(XS = list.put(R.XS, 0, 2), N = R.XS[0])
    TALK TO THE HAND R.N
    R = ROW(N = R.XS[0], XS = list.put(R.XS, 0, 3))
    TALK TO THE HAND R.N
""", ["34", "1", "2"])
    costs["queue constructor"] = execute(row + """IT'S SHOWTIME
    LIQUID METAL R = ROW(XS = priority.push(priority.new(2), 9, 0), N = 1)
    R = ROW(XS = priority.pop(R.XS), N = R.N - 1)
    R = ROW(N = R.N + 1, XS = priority.push(R.XS, R.N, 0))
    TALK TO THE HAND R.XS[2] + R.N
""", ["1"])
    print("Explicit copy bytes by (heap, shared)", costs)
    assert costs == {"constructor": 512, "queue constructor": 16, "exit": 0,
                     (False, False): 0, (False, True): 2048,
                     (True, False): 16, (True, True): 16 + 32 * 40}
