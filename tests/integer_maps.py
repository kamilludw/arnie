"""Check key type identity, effect order, alias isolation and direct integer storage."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def invoke(command, *args, error=None):
    p = subprocess.run([sys.argv[1], command, source, *args], capture_output=True)
    if error:
        assert p.returncode == 1 and error.encode() in p.stderr and not p.stdout, p
    else:
        assert p.returncode == 0 and not p.stderr, p
    return p.stdout


def execute(program, expected):
    source.write_text(program)
    source.write_bytes(invoke("fmt", "--stdout"))
    invoke("fmt", "--check")
    code = invoke("emit-c")
    assert invoke("emit-c") == code
    exe = source.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-fsanitize=address,undefined", "-DARNIE_ARC_STATS",
                    "-DARNIE_MAP_STATS", "-fno-sanitize-recover=all", "-x", "c", "-", "-o", exe],
                   input=code, check=True)
    p = subprocess.run([exe], capture_output=True, check=True)
    assert p.stdout.decode().splitlines() == expected, p
    assert b" live=0 live_bytes=0 " in p.stderr, p
    return p.stderr


effects = """WHAT'S IN THIS ITEM
    LABEL: string

WHAT'S IN THIS BOX
    ROWS: [{int: ITEM}]

DO IT LEARN IT WELL KEY(K: int) int
    TALK TO THE HAND K
    TAKE IT BACK K

DO IT LEARN IT WELL VALUE(S: string) ITEM
    TALK TO THE HAND S
    TAKE IT BACK ITEM(LABEL = string.concat(S, "!"))

DO IT LEARN IT WELL READ(M: {int: ITEM}) {int: ITEM}
    TALK TO THE HAND "read"
    TAKE IT BACK M

LEARN IT WELL COPY(X: [{int: ITEM}]) [{int: ITEM}]
    TAKE IT BACK X[0..list.length(X)]

IT'S SHOWTIME
    LIQUID METAL M={KEY(-1):VALUE("a"),KEY(0):VALUE("b"),KEY(-1):VALUE("c")}
    STAY HERE OLD = BOX(ROWS = COPY([M, {}]))
    M = map.put(READ(M), KEY(-1), VALUE("d"))
    STAY HERE FOUND = READ(M)[KEY(-1)]
    WHAT IF THIS IS A DREAM FOUND != NO CHANCE
        TALK TO THE HAND FOUND.LABEL
        M = map.put(M, -1, FOUND)
    M = map.delete(READ(M), KEY(-1))
    M = map.put(map.delete(M, 10), -1, VALUE("e"))
    REPEAT K, V in M
        TALK TO THE HAND K + 10
        TALK TO THE HAND V.LABEL
        M = {}
    REPEAT V in OLD.ROWS[0]
        TALK TO THE HAND V.LABEL
    TALK TO THE HAND OLD.ROWS[1][0] == NO CHANCE
    STAY HERE X: [{int: string}] = []
    TALK TO THE HAND list.length(X)
"""

growth = """IT'S SHOWTIME
    LIQUID METAL M: {int: int} = {}
    REPEAT map.length(M) < 4096
        STAY HERE I = map.length(M)
        M = map.put(M, I * 4294967296, I)
    LIQUID METAL SUM = 0
    REPEAT K, V in M
        STAY HERE HIT = M[K]
        WHAT IF THIS IS A DREAM HIT != NO CHANCE
            SUM = SUM + HIT + V
    TALK TO THE HAND SUM
    TALK TO THE HAND M[-1] == NO CHANCE
    STAY HERE SINGLE = {1: 2}
    TALK TO THE HAND map.length(map.delete(SINGLE, 1))
"""

with tempfile.TemporaryDirectory() as directory:
    source = Path(directory) / "keys.arn"
    execute(effects, ["-1", "a", "0", "b", "-1", "c", "read", "-1", "d", "read", "-1",
                      "d!", "read", "-1", "e", "10", "b!", "9", "e!", "c!", "b!", "AFFIRMATIVE", "0"])
    symbols = json.loads(invoke("context", "--name", "COPY"))["symbols"]
    assert symbols[0]["params"][0]["type"] == "[{int: ITEM}]", symbols
    assert symbols[0]["results"] == ["[{int: ITEM}]"], symbols
    stats = execute(growth, [str(4096 * 4095), "AFFIRMATIVE", "0"])
    assert b"ARC allocations=0 " in stats, stats
    # Include the extra singleton table in the growth count.
    counts = re.search(rb"growths=12 probes=(\d+) max_probe=(\d+)", stats)
    assert counts and int(counts[1]) < 50000 and int(counts[2]) < 100, stats
    print(stats.decode(), end="")
    for binding, code in [
        ('= {1: 2, "1": 3}', "E010"), ('= {"1": 2, 1: 3}', "E010"),
        ('= {1: 2, 2: "a"}', "E010"), ('= {1: 2, 2}', "E005"),
        ('= {1: 2}["1"]', "E010"), ('= {1: 2}[NEGATIVE]', "E010"),
        ('= map.put({1: 2}, "1", 2)', "E010"), ('= map.delete({1: 2}, "1")', "E010"),
        ('= map.put({1: 2}, 2, "a")', "E010"), ('= map.put({1: 2}, 1)', "E021"),
        (': {int: int} = {"1": 2}', "E010"), ('= [{1: 2}, {"1": 2}]', "E010"),
        (': {int: int?} = {}', "E017"), (': {int: int}? = {}', "E017"),
        ('= {AFFIRMATIVE: 2}', "E010"), ('= {1.0: 2}', "E010"),
        ('= {bytes.encode("a"): 2}', "E010"),
    ]:
        source.write_text(f"IT'S SHOWTIME\n    STAY HERE X {binding}\n    STAY HERE _ = X\n")
        invoke("check", error=code)
    source.write_text("""DO IT LEARN IT WELL KEY() int
    TALK TO THE HAND 1
    TAKE IT BACK 1

LEARN IT WELL GET() {int: int}
    TAKE IT BACK {KEY(): 0}

IT'S SHOWTIME
    TALK TO THE HAND map.length(GET())
""")
    invoke("check", error="E018")
    source.write_text("WHAT'S IN THIS NODE\n    LINKS: [{int: NODE}]\n\nIT'S SHOWTIME\n    TALK TO THE HAND 0\n")
    invoke("check", error="E017: cyclic record ownership")
    source.write_text("IT'S SHOWTIME\n    TALK TO THE HAND {1: 2}[1]\n")
    invoke("check", error="E010: check against NO CHANCE")
