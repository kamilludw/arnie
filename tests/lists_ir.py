"""Check verified list operations against the ordinary compiler."""
from pathlib import Path
import subprocess
import sys
import tempfile


def run(*args, status=0):
    p = subprocess.run(args, capture_output=True, timeout=30)
    assert p.returncode == status, p
    if status:
        assert not p.stdout and p.stderr, p
        return p.stderr
    if args[0] == root / "run":
        assert b" live=0 live_bytes=0 " in p.stderr and p.stderr.count(b"\n") == 1, p
    else:
        assert not p.stderr, p
    return p.stdout


source = """WHAT'S IN THIS Row
    word: string

LEARN IT WELL first(xs: [Row]) string
    REPEAT row in xs
        TAKE IT BACK row.word
    TAKE IT BACK "empty"

IT'S SHOWTIME
    STAY HERE a = Row(word = string.concat("a", "b"))
    LIQUID METAL xs = [a, a, a, a]
    STAY HERE alias = xs
    REPEAT i, row in xs
        xs = list.append(xs, row)
        WHAT IF THIS IS A DREAM i == 0
            GO ON
        TALK TO THE HAND i
        WHAT IF THIS IS A DREAM i == 2
            ABORT MISSION
    TALK TO THE HAND list.length(alias)
    TALK TO THE HAND list.length(xs)
    REPEAT row in xs
        xs = []
        TALK TO THE HAND row.word
    TALK TO THE HAND first(xs)
    TALK TO THE HAND first(alias[1..3])
    TALK TO THE HAND list.length(alias[4..4])
    REPEAT list.length(xs) < 50000
        xs = list.append(xs, a)
    TALK TO THE HAND xs[49999].word
    TALK TO THE HAND [1, 2, 3][1 + 1]
"""

with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    a = sys.argv[1]
    main = root / "main.arn"
    for old, new in [('xs[49999]', 'xs[NEGATIVE]'), ('[a, a, a, a]', '[a, 2]'),
                     ('[1..3]', '[1..'), ('first(xs)', 'first([row])')]:
        main.write_text(source.replace(old, new))
        assert run(a, "emit-ir", main, status=1) == run(a, "check", main, status=1)
    for expr in ["", "[-1]", "[1]", "[1..0]", "[0..2]"]:
        main.write_text(source if not expr else "IT'S SHOWTIME\n    STAY HERE _ = [1]" + expr + "\n")
        run(a, "fmt", main, "--check")
        if not expr:
            for command in ("ir", "ir-opt"):
                graph = run(a, command, main)
                assert graph == run(a, command, main) and b"append " in graph
        for cmd in ("emit-c", "emit-ir"):
            c = root / "out.c"
            c.write_bytes(run(a, cmd, main))
            assert c.read_bytes() == run(a, cmd, main)
            run("cc", "-std=c17", "-DARNIE_ARC_STATS", "-fsanitize=address,undefined",
                "-fno-sanitize-recover=all", c, "-o", root / "run")
            if expr:
                assert run(root / "run", status=1) == b"line 2: list range out of bounds\n"
            else:
                assert run(root / "run") == b"1\n2\n4\n7\n" + b"ab\n" * 7 + b"empty\nab\n0\nab\n3\n"

    # Count the backing arrays and storage headers as well as managed
    # strings. Geometric growth reallocates existing arrays in place or
    # moves them, leaving the number of outstanding allocations unchanged.
    main.write_text(source)
    c.write_text("""#include <stdlib.h>
static long outstanding;
static void *allocate(size_t n) { ++outstanding; return malloc(n); }
static void deallocate(void *p) { if (p) --outstanding; free(p); }
#define malloc allocate
#define free deallocate
#define main generated_main
#define ARNIE_LIST_STATS
""" + run(a, "emit-ir", main).decode() + """
#undef main
int main(void) {
    int result = generated_main();
    return result || outstanding != 0 || list_capacity_changes > 32;
}
""")
    run("cc", "-std=c17", "-DARNIE_ARC_STATS", "-fsanitize=address,undefined",
        "-fno-sanitize-recover=all", c, "-o", root / "run")
    assert run(root / "run") == b"1\n2\n4\n7\n" + b"ab\n" * 7 + b"empty\nab\n0\nab\n3\n"

    main.write_text("""DO IT LEARN IT WELL mark(x: int) int
    TALK TO THE HAND x
    TAKE IT BACK x

IT'S SHOWTIME
    REPEAT n in list.append([mark(7), mark(8)], mark(9))[mark(1)..mark(3)]
        TALK TO THE HAND n
""")
    run(a, "fmt", main, "--check")
    c.write_bytes(run(a, "emit-ir", main))
    run("cc", "-std=c17", "-DARNIE_ARC_STATS", c, "-o", root / "run")
    assert run(root / "run") == b"7\n8\n9\n1\n3\n8\n9\n"

    main.write_text(Path("src/syntax/verify.arn").read_text() + """
IT'S SHOWTIME
    TALK TO THE HAND validShape(instruction("list", " int", " int", " int[]"), "", {})
    TALK TO THE HAND validShape(instruction("append", " int", " int[] float", " int[]"), "", {})
    TALK TO THE HAND validShape(instruction("index", " int", " int[] int", " string"), "", {})
    TALK TO THE HAND validShape(instruction("slice", " int", " int[] int", " int[]"), "", {})
    TALK TO THE HAND validShape(instruction("length", " int", " int[]", " bool"), "", {})
""")
    assert run(a, "run", main) == b"AFFIRMATIVE\n" + b"NEGATIVE\n" * 4

    # Keep the shared list runtime byte-compatible with ordinary builds.
    main.write_text(source)
    assert run(a, "emit-c", main).count(b"static void element_arc(int,void *,int);") == 1
