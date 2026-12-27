"""Compare insertion order, snapshot ownership and growth in both emitters."""
from pathlib import Path
import subprocess
import sys
import tempfile


def run(*args, status=0):
    p = subprocess.run(args, capture_output=True, timeout=45)
    assert p.returncode == status, p
    if status:
        assert not p.stdout and p.stderr, p
        return p.stderr
    if args[0] == root / "run":
        assert b" live=0 live_bytes=0 " in p.stderr, p
        assert b"growths=14 probes=10277 max_probe=5" in p.stderr, p
        print(p.stderr.decode(), end="")
    else:
        assert not p.stderr, p
    return p.stdout


source = """WHAT'S IN THIS Row
    word: string

WHAT'S IN THIS Table
    rows: {string: Row}

DO IT LEARN IT WELL mark(s: string) string
    TALK TO THE HAND s
    TAKE IT BACK string.concat("", s)

LEARN IT WELL first(m: {string: Row}) string
    REPEAT row in m
        TAKE IT BACK row.word
    TAKE IT BACK "empty"

IT'S SHOWTIME
    LIQUID METAL m = {mark("a"): Row(word = mark("one")), "i": Row(word = "two"), "a": Row(word = mark("three"))}
    STAY HERE old = Table(rows = m)
    m = map.put(map.delete(m, "a"), mark("a"), Row(word = mark("four")))
    REPEAT key, row in map.delete(m, "")
        m = {}
        TALK TO THE HAND key
        TALK TO THE HAND row.word
    TALK TO THE HAND first(old.rows)
    TALK TO THE HAND first({})
    TALK TO THE HAND m["i"] == NO CHANCE
    STAY HERE result = old.rows["a"]
    WHAT IF THIS IS A DREAM result != NO CHANCE
        TALK TO THE HAND result.word
    STAY HERE b = {"": bytes.encode("hi")}[""]
    WHAT IF THIS IS A DREAM b != NO CHANCE
        TALK TO THE HAND bytes.length(b)
    TALK TO THE HAND {"é": 2.0}["e"] == NO CHANCE
    TALK TO THE HAND {"": NEGATIVE}[""] != NO CHANCE
    LIQUID METAL table: {string: string} = {}
    LIQUID METAL k = ""
    REPEAT map.length(table) < 1024
        k = string.concat(k, "x")
        table = map.put(table, k, k)
    STAY HERE alias = table
    table = map.put(table, "", "new")
    TALK TO THE HAND alias[""] == NO CHANCE
    TALK TO THE HAND map.length(table)
"""

with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    a = sys.argv[1]
    main = root / "main.arn"
    for binding in (" = {1: 2}", ": {int: int} = {}"):
        main.write_text(f"IT'S SHOWTIME\n    STAY HERE M{binding}\n    TALK TO THE HAND map.length(M)\n")
        run(a, "check", main)
        for command in ("emit-ir", "ir", "ir-opt"):
            assert b"unsupported IR body" in run(a, command, main, status=1)
    for expr in ['{AFFIRMATIVE: 2}', '{"x": 1, "y": ""}', '{"": 1}[1]', '{"x":}', '{}']:
        main.write_text("IT'S SHOWTIME\n    STAY HERE _ = " + expr + "\n")
        assert run(a, "emit-ir", main, status=1) == run(a, "check", main, status=1)
    main.write_text(source)
    main.write_bytes(run(a, "fmt", main, "--stdout"))
    run(a, "fmt", main, "--check")
    for cmd in ("emit-c", "emit-ir"):
        c = root / "out.c"
        c.write_bytes(run(a, cmd, main))
        assert c.read_bytes() == run(a, cmd, main)
        run("cc", "-std=c17", "-DARNIE_ARC_STATS", "-DARNIE_MAP_STATS",
            "-fsanitize=address,undefined", "-fno-sanitize-recover=all", c, "-o", root / "run")
        assert run(root / "run") == (b"a\none\nthree\na\nfour\ni\ntwo\na\nfour\nthree\nempty\n"
                                     b"AFFIRMATIVE\nthree\n2\n" + b"AFFIRMATIVE\n" * 3 + b"1025\n")
    for cmd in ("ir", "ir-opt"):
        graph = run(a, cmd, main)
        assert graph == run(a, cmd, main) and b"map.get " in graph

    # ARC reports strings and bytes. Include every table, slot array and
    # dense allocation in the balance, including early loop returns.
    for cmd in ("emit-c", "emit-ir"):
        c.write_text("""#include <stdlib.h>
static long outstanding;
static void *allocate(size_t n) { ++outstanding; return malloc(n); }
static void *zeroed(size_t n, size_t s) { ++outstanding; return calloc(n,s); }
static void deallocate(void *p) { if (p) --outstanding; free(p); }
#define malloc allocate
#define calloc zeroed
#define free deallocate
#define main generated_main
""" + run(a, cmd, main).decode() + """
#undef main
int main(void) {
    int result = generated_main();
    return result || outstanding != 0;
}
""")
        run("cc", "-std=c17", "-DARNIE_ARC_STATS", "-DARNIE_MAP_STATS",
            "-fsanitize=address,undefined", "-fno-sanitize-recover=all", c, "-o", root / "run")
        run(root / "run")

    main.write_text(Path("src/syntax/verify.arn").read_text() + """
IT'S SHOWTIME
    STAY HERE types = {"kind int?": "record"}
    TALK TO THE HAND validShape(instruction("map.get", " int", " int[:] string", " int?"), "", types)
    TALK TO THE HAND validShape(instruction("map.get", " int", " int[:] int", " int?"), "", types)
    TALK TO THE HAND validShape(instruction("map.get", " int", " int[:] string", " int"), "", types)
    TALK TO THE HAND validShape(instruction("map.put", " int", " int[:] string float", " int[:]"), "", types)
    TALK TO THE HAND validShape(instruction("map.key", " int", " int[:] int", " int"), "", types)
""")
    assert run(a, "run", main) == b"AFFIRMATIVE\n" + b"NEGATIVE\n" * 4
