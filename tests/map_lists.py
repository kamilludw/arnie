"""Native map slots, projections, type identities and cleanup."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
program = """WHAT'S IN THIS BOX
    ROWS: [{string: CARD}]

WHAT'S IN THIS CARD
    LABEL: string

DO IT LEARN IT WELL MARK(S: string) string
    TALK TO THE HAND S
    TAKE IT BACK string.concat(S, "!")

LEARN IT WELL COPY(XS: [{string: CARD}]) [{string: CARD}]
    TAKE IT BACK XS[0..list.length(XS)]

IT'S SHOWTIME
    STAY HERE EMPTY: [{string: CARD}] = []
    STAY HERE START = list.append(EMPTY, {})
    STAY HERE B = BOX(ROWS = [{}, {"x": CARD(LABEL = "end")}])
    TALK TO THE HAND map.length(START[0])
    TALK TO THE HAND map.length(B.ROWS[1])
    LIQUID METAL XS = [{MARK("a"): CARD(LABEL = MARK("one"))}, {MARK("b"): CARD(LABEL = MARK("two"))}]
    XS = list.put(XS, 0, XS[0])
    STAY HERE OLD = XS
    STAY HERE SAVED = COPY(XS)
    XS = list.put(XS, 0, map.put(XS[0], "a!", CARD(LABEL = "new")))
    REPEAT I, ROW in XS
        REPEAT VALUE in ROW
            TALK TO THE HAND VALUE.LABEL
        XS = list.put(XS, I, {})
    TALK TO THE HAND map.length(XS[0])
    STAY HERE FOUND = OLD[0]["a!"]
    WHAT IF THIS IS A DREAM FOUND != NO CHANCE
        TALK TO THE HAND FOUND.LABEL
    REPEAT ITEM in SAVED[1]
        TALK TO THE HAND ITEM.LABEL
    TALK TO THE HAND list.length(COPY([]))
    TALK TO THE HAND list.length([{"a": 1}, {}])
"""

tasks = """WHAT THE HELL ARE YOU RESULT
    COUNT(int)

LEARN IT WELL SIZE(M: {string: int}) RESULT
    TAKE IT BACK RESULT.COUNT(map.length(M))

LEARN IT WELL EXTEND(XS: [{string: int}], K: string, V: int) int
    STAY HERE NEXT = map.put(XS[0], K, V)
    STAY HERE FOUND = NEXT[K]
    WHAT IF THIS IS A DREAM FOUND != NO CHANCE
        TAKE IT BACK FOUND
    TAKE IT BACK -1

IT'S SHOWTIME
    STAY HERE XS = [{"a": 1}]
    HE HAD TO SPLIT
        STAY HERE A = EXTEND(XS, "b", 11)
        STAY HERE B = EXTEND(XS, "c", 22)
    TALK TO THE HAND A
    TALK TO THE HAND B
    TALK TO THE HAND map.length(XS[0])
    TALK TO THE HAND XS[0]["b"] == NO CHANCE
    TALK TO THE HAND task.workers(XS, 2, SIZE)[0] == RESULT.COUNT(1)
"""

with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "main.arn"
    exe = path.with_suffix("")

    def generated(source, expected, *flags):
        path.write_text(source)
        path.write_bytes(subprocess.check_output([compiler, "fmt", path, "--stdout"]))
        subprocess.run([compiler, "fmt", path, "--check"], check=True)
        code = subprocess.check_output([compiler, "emit-c", path])
        subprocess.run(["cc", "-std=c17", "-O2", "-pthread", *flags,
                        "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                        "-x", "c", "-", "-o", exe], input=code, check=True)
        p = subprocess.run([exe], env=dict(os.environ, ARNIE_TASK_TRACE="1"),
                           capture_output=True, text=True, check=True)
        assert p.stdout.splitlines() == expected, p
        if "-DARNIE_ARC_STATS" in flags:
            assert " live=0 live_bytes=0 " in p.stderr, p
        return p.stderr

    generated(program, ["0", "1", "a", "one", "b", "two", "new", "two!", "0",
                        "one!", "two!", "0", "2"], "-DARNIE_ARC_STATS")
    symbols = json.loads(subprocess.check_output([compiler, "context", path, "--name", "COPY"]))["symbols"]
    assert symbols[0]["params"][0]["type"] == "[{string: CARD}]", symbols
    assert symbols[0]["results"] == ["[{string: CARD}]"], symbols
    expected = ["11", "22", "1", "AFFIRMATIVE", "AFFIRMATIVE"]
    assert generated(tasks, expected).count(" call thread\n") == 2
    trace = generated(tasks, expected, "-DARNIE_DETERMINISTIC", "-DARNIE_ARC_STATS", "-DARNIE_MAP_STATS")
    assert trace.count(" call inline\n") == 2, trace
    # One initial insert, four probes per child and a final parent miss.
    assert "growths=1 probes=10 max_probe=1" in trace.splitlines(), trace

    for binding, error in [
        ('= [{"a": 1}, {"b": "two"}]', "E010: inconsistent list element"),
        ('= list.put([{"a": 1}], 0, {"b": NEGATIVE})', "E010: wrong element type"),
        ('= list.append([{"a": 1}], 2)', "E010: wrong element type"),
        ('= [{}]', "E010: empty map"),
        ('= [[1]]', "E010: nested lists"),
        ('= [{1}]', "E010"),
        (': [{bool: string}] = []', "E017"),
        (': [{string: int?}] = []', "E017"),
        (': [{string: int}?] = []', "E017"),
        (': [{string: int}]? = []', "E017"),
        (': [{string: [int]}] = []', "E017"),
        (': [{string: int}] = [{"x": "y"}]', "E010"),
    ]:
        path.write_text(f"IT'S SHOWTIME\n    STAY HERE X{binding}\n    TALK TO THE HAND list.length(X)\n")
        bad = subprocess.run([compiler, "check", path], capture_output=True, text=True)
        assert bad.returncode == 1 and error in bad.stderr, (binding, bad)

    path.write_text("WHAT'S IN THIS NODE\n    EDGES: [{string: NODE}]\n\nIT'S SHOWTIME\n    TALK TO THE HAND 0\n")
    bad = subprocess.run([compiler, "check", path], capture_output=True, text=True)
    assert bad.returncode == 1 and "E017: cyclic record ownership" in bad.stderr, bad
    path.write_text("IT'S SHOWTIME\n    STAY HERE XS: [{string: int}] = []\n    STAY HERE _ = XS[0]\n")
    bad = subprocess.run([compiler, "run", path], capture_output=True, text=True)
    assert (bad.returncode, bad.stderr) == (1, "line 3: list range out of bounds\n"), bad

    # Keep ordinary checks in force through an element expression.
    for source, error in [
        ("""IT'S SHOWTIME
    STAY HERE XS = [{"a": 1}]
    TALK TO THE HAND XS[0]["a"]
""", "E010: check against NO CHANCE"),
        ("""IT'S SHOWTIME
    REPEAT ROW in [{"a": 1}]
        TALK TO THE HAND map.length(ROW)
    TALK TO THE HAND map.length(ROW)
""", "E007: unknown local"),
        ("""IT'S SHOWTIME
    STAY HERE Q = task.queue([{"a": 1}], 1)
""", "E010: expected a list of unmanaged items"),
        ("""DO IT LEARN IT WELL MARK() int
    TALK TO THE HAND 1
    TAKE IT BACK 1

LEARN IT WELL GET() [{string: int}]
    TAKE IT BACK [{"x": MARK()}]

IT'S SHOWTIME
    TALK TO THE HAND list.length(GET())
""", "E018: pure function"),
    ]:
        path.write_text(source)
        bad = subprocess.run([compiler, "check", path], capture_output=True, text=True)
        assert bad.returncode == 1 and error in bad.stderr, (source, bad)
