"""Check local borrows against dynamic field counts and escaping snapshots."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from call_updates import run
from record_reads import measure


rows = """WHAT'S IN THIS LABEL
    NAME: string
    RAW: bytes

WHAT THE HELL ARE YOU NOTE
    TEXT(string)
    EMPTY

WHAT'S IN THIS ROW
    TAG: LABEL
    INFO: NOTE

LEARN IT WELL MAKE(N: int) ROW
    TAKE IT BACK ROW(TAG = LABEL(NAME = "row{N}", RAW = bytes.encode("x{N}")), INFO = NOTE.TEXT("info{N}"))

"""

escapes = rows + """LEARN IT WELL KEEP(ROWS: [ROW]) () => string
    STAY HERE FIRST = ROWS[0]
    TAKE IT BACK () string => FIRST.TAG.NAME

LEARN IT WELL PICK(ROWS: [ROW], DEFAULT: ROW, N: int) ROW
    REPEAT ITEM in ROWS
        WHAT IF THIS IS A DREAM N == 0
            TAKE IT BACK ITEM
        TAKE IT BACK PICK([MAKE(N)], ITEM, N - 1)
    TAKE IT BACK DEFAULT

LEARN IT WELL MESSAGE(R: ROW) string
    HOW DO I LOOK R.INFO
        TEXT(S)
            TAKE IT BACK S
        EMPTY
            TAKE IT BACK ""

LEARN IT WELL SIZE(R: ROW) int
    TAKE IT BACK string.length(MESSAGE(R))

IT'S SHOWTIME
    STAY HERE F = KEEP([MAKE(1)])
    TALK TO THE HAND F()
    TALK TO THE HAND PICK([MAKE(2)], MAKE(3), 20).TAG.NAME
    LIQUID METAL SOURCE = [MAKE(4), MAKE(5), MAKE(6)]
    LIQUID METAL RESULT = MAKE(0)
    STAY HERE ORIGINAL = SOURCE[0]
    REPEAT I, ITEM in SOURCE
        SOURCE = []
        WHAT IF THIS IS A DREAM I == 0
            GO ON
        RESULT = ITEM
        ABORT MISSION
    TALK TO THE HAND ORIGINAL.TAG.NAME
    TALK TO THE HAND RESULT.TAG.NAME
    STAY HERE TEMP = [MAKE(7)][0]
    TALK TO THE HAND MESSAGE(TEMP)
    LIQUID METAL CHOICE = NOTE.TEXT(string.concat("a", "b"))
    HOW DO I LOOK CHOICE
        TEXT(S)
            CHOICE = NOTE.EMPTY
            TALK TO THE HAND S
        EMPTY
            TALK TO THE HAND "unexpected"
    REPEAT R in SOURCE
        TALK TO THE HAND R.TAG.NAME
    STAY HERE ROWS = [MAKE(8)]
    REPEAT R in ROWS[0..1]
        HE HAD TO SPLIT
            STAY HERE A = SIZE(R)
            STAY HERE B = SIZE(R)
        TALK TO THE HAND A
        TALK TO THE HAND B
        TALK TO THE HAND bytes.length(R.TAG.RAW)
"""


shared = """WHAT'S IN THIS BOX
    DATA: [string]

WHAT'S IN THIS OUTER
    CHILD: BOX

LEARN IT WELL GROW(B: OUTER, N: int) int
    LIQUID METAL LOCAL = B.CHILD.DATA
    LOCAL = list.append(LOCAL, "n{N}")
    TAKE IT BACK list.length(LOCAL) + string.length(LOCAL[1])

IT'S SHOWTIME
    STAY HERE ITEMS = [OUTER(CHILD = BOX(DATA = [string.concat("a", "b")]))]
    STAY HERE FIRST = ITEMS[0]
    REPEAT ITEM in ITEMS
        HE HAD TO SPLIT
            STAY HERE A = GROW(FIRST, 1)
            STAY HERE B = GROW(ITEM, 20)
        TALK TO THE HAND A + B
    TALK TO THE HAND list.length(FIRST.CHILD.DATA)
    TALK TO THE HAND ITEMS[0].CHILD.DATA[0]
"""


effects = rows + """DO IT LEARN IT WELL INDEX() int
    TALK TO THE HAND "index"
    TAKE IT BACK 0

DO IT LEARN IT WELL STOP(ROWS: [ROW]) int
    STAY HERE CURRENT = ROWS[INDEX()]
    REPEAT ITEM in ROWS
        HOW DO I LOOK ITEM.INFO
            TEXT(S)
                TALK TO THE HAND S
                TALK TO THE HAND CURRENT.TAG.NAME
                HASTA LA VISTA, BABY 0
            EMPTY
                GO ON
    TAKE IT BACK -1

IT'S SHOWTIME
    TALK TO THE HAND STOP([MAKE(3)])
"""


collections = """WHAT'S IN THIS BATCH
    TITLE: string
    LABELS: [string]
    VALUES: {string: int}

IT'S SHOWTIME
    STAY HERE BATCHES = [BATCH(TITLE = string.concat("a", "b"), LABELS = ["first"], VALUES = {"first": 1})]
    STAY HERE START = BATCHES[0]
    REPEAT B in BATCHES
        STAY HERE MORE = list.append(B.LABELS, "second")
        STAY HERE EXTRA = map.put(B.VALUES, "second", 2)
        STAY HERE CHANGE = list.put(B.LABELS, 0, "updated")
        STAY HERE UPDATED = map.put(B.VALUES, "first", 3)
        TALK TO THE HAND MORE[1]
        TALK TO THE HAND map.length(EXTRA)
        TALK TO THE HAND CHANGE[0]
        TALK TO THE HAND map.length(UPDATED)
        TALK TO THE HAND B.TITLE
    TALK TO THE HAND START.LABELS[0]
    TALK TO THE HAND list.length(START.LABELS)
    TALK TO THE HAND map.length(START.VALUES)
    TALK TO THE HAND BATCHES[0].TITLE
    REPEAT VALUE in START.VALUES
        TALK TO THE HAND VALUE
"""


def checks(compiler, path):
    code, retains, _ = measure(compiler, path, collections,
                               b"second\n2\nupdated\n1\nab\nfirst\n1\n1\nab\n1\n", True)
    # One dynamic title retained at construction. Both projected stores
    # must preserve their original keys and elements after growth and updates.
    assert retains == 1, retains
    assert b"arcRecord0(" not in code.split(b"int main(void){", 1)[1]
    measure(compiler, path, effects, b"index\ninfo3\nrow3\n", True)
    path.write_text(effects.replace("DO IT LEARN IT WELL STOP", "LEARN IT WELL STOP"))
    p = subprocess.run([compiler, "check", path, "--json"], capture_output=True, timeout=60)
    assert p.returncode == 1 and json.loads(p.stderr)["code"] == "E018", p
    # ARC counters force deterministic execution. Also run native task workers.
    for program, expected in [
        (shared, b"9\n1\nab\n"),
        (escapes, b"row1\nrow1\nrow4\nrow5\ninfo7\nab\n5\n5\n2\n"),
    ]:
        measure(compiler, path, program, expected, True)
        assert run(compiler, "run", path) == expected
    header = rows + """IT'S SHOWTIME
    STAY HERE ROWS = [MAKE(1)]
"""
    for before, after, code in [
        ("ROWS[0]", "ROWS[0", "E005"),
        ("ROWS[0]", "ROWS[AFFIRMATIVE]", "E010"),
        ("TALK TO THE HAND R.TAG.NAME", "R = MAKE(2)", "E013"),
        ("R.TAG.NAME", "MISSING.TAG.NAME", "E007"),
    ]:
        probe = header + """    STAY HERE R = ROWS[0]
    TALK TO THE HAND R.TAG.NAME
"""
        path.write_text(probe.replace(before, after))
        p = subprocess.run([compiler, "check", path, "--json"], capture_output=True, timeout=60)
        assert p.returncode == 1 and json.loads(p.stderr)["code"] == code, p

    # Compare with the cost of construction and a direct projection.
    _, baseline, _ = measure(compiler, path, header + """    TALK TO THE HAND ROWS[0].TAG.NAME
""", b"row1\n", True)
    costs = {}
    for name, body, expected in [
        ("loop", """    REPEAT R in ROWS
        TALK TO THE HAND R.TAG.NAME
""", b"row1\n"),
        ("index", """    STAY HERE R: ROW = ROWS[0]
    TALK TO THE HAND R.TAG.NAME
""", b"row1\n"),
        ("arm", """    HOW DO I LOOK ROWS[0].INFO
        TEXT(S)
            TALK TO THE HAND S
        EMPTY
            TALK TO THE HAND "unexpected"
""", b"info1\n"),
    ]:
        _, retains, _ = measure(compiler, path, header + body, expected, True)
        costs[name] = retains - baseline
    assert costs == {"loop": 0, "index": 0, "arm": 0}, costs


with tempfile.TemporaryDirectory() as folder:
    checks(Path(sys.argv[1]).resolve(), Path(folder) / "main.arn")
