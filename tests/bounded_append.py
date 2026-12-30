"""Exercise loop bounds, ownership, fallbacks and optional paired measurements."""
from pathlib import Path
import subprocess
import sys
import tempfile

from small_allocations import meter

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import rss, run, slow, stats


def check(text, expected, changes, copied=0):
    path.write_text(text)
    run([compiler, "fmt", path, "--stdout"], text.encode())
    code = subprocess.check_output([compiler, "emit-c", path])
    run([compiler, "emit-c", path], code)
    exe = path.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-DARNIE_LIST_STATS", "-DARNIE_ARC_STATS",
                    "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "-x", "c", "-", "-o", exe], input=code, check=True)
    p = subprocess.run([exe], capture_output=True, check=True, timeout=30)
    assert p.stdout == expected and b" live=0 live_bytes=0 " in p.stderr, p
    assert p.stderr.startswith(f"LIST copied_bytes={copied} capacity_changes={changes}\n".encode()), p
    return code


literal = """IT'S SHOWTIME
    LIQUID METAL XS: [int] = []
    REPEAT X in [1, 2, 3, 4, 5, 6, 7, 8]
        XS = list.append(XS, X)
    TALK TO THE HAND list.length(XS)
"""


def cases():
    path.write_text("IT'S SHOWTIME\n    TALK TO THE HAND [1][0]\n")
    assert b"list_reserve(" not in subprocess.check_output([compiler, "emit-c", path])
    check(literal, b"8\n", 1)
    check(literal.replace("XS: [int] = []", "XS = [0]"), b"9\n", 2)
    check("""IT'S SHOWTIME
    STAY HERE EMPTY: [int] = []
    LIQUID METAL WORDS: [string] = []
    REPEAT N in EMPTY
        WORDS = list.append(WORDS, string.fromInt(N))
    STAY HERE NS = list.fill(20, 30)
    REPEAT I, X in NS[3..19]
        WORDS = list.append(WORDS, string.fromInt(X + I))
    STAY HERE OLD = WORDS
    REPEAT WORD in WORDS
        WORDS = list.append(WORDS, WORD)
    TALK TO THE HAND OLD[15]
    TALK TO THE HAND list.length(OLD)
    TALK TO THE HAND WORDS[31]
""", b"45\n16\n45\n", 3, 128)
    for body, n, changes in [
        ("WHAT IF THIS IS A DREAM X > 4\n            XS = list.append(XS, X)", 4, 3),
        ("XS = list.append(XS, X)\n        ABORT MISSION", 1, 1),
        ("WHAT IF THIS IS A DREAM X > 2\n            GO ON\n        XS = list.append(XS, X)", 2, 2),
        ("XS = list.append(XS, X)\n        XS = list.append(XS, X)", 16, 5),
    ]:
        code = check(literal.replace("XS = list.append(XS, X)", body), f"{n}\n".encode(), changes)
        assert b" = list_reserve(" not in code
    code = check(literal.replace("X in [1, 2, 3, 4, 5, 6, 7, 8]", "list.length(XS) < 8")
                 .replace("XS, X)", "XS, 0)"), b"8\n", 4)
    assert b" = list_reserve(" not in code
    # A fault in the first item precedes any speculative storage request.
    path.write_text(literal.replace("XS, X)", "XS, XS[X])"))
    code = subprocess.check_output([compiler, "emit-c", path])
    assert code.index(b" = list_reserve(") > code.rindex(b"checkedFailure(")
    p = subprocess.run([compiler, "run", path], capture_output=True, timeout=30)
    assert p.returncode == 1 and not p.stdout and p.stderr == b"line 4: list range out of bounds\n", p
    for replacement, error in [("NEGATIVE", b"E010"), ("X +", b"E004"), ("MISSING", b"E007")]:
        path.write_text(literal.replace("XS, X)", f"XS, {replacement})"))
        p = subprocess.run([compiler, "check", path], capture_output=True, timeout=30)
        assert p.returncode == 1 and not p.stdout and error in p.stderr, p


def imported():
    lib = path.parent / "CONVERT"
    lib.mkdir()
    (lib / "apply.arn").write_text("""## Copy each number.
TURN IT ON LEARN IT WELL COPY(XS: [int]) [int]
    LIQUID METAL YS: [int] = []
    REPEAT X in XS
        YS = list . append (YS, X)
    TAKE IT BACK YS
""")
    path.write_text("""I HAVE DETAILED FILES CONVERT

IT'S SHOWTIME
    TALK TO THE HAND CONVERT.COPY([4, 5, 6])[2]
""")
    assert b" = list_reserve(" in subprocess.check_output([compiler, "emit-c", path])
    exe = path.with_suffix("")
    for jobs in ("1", "2", "2"):
        run([compiler, "build", path, "-o", exe, "--cache", path.parent / ("cache"+jobs),
             "--jobs", jobs], b"")
        run([exe], b"6\n")


def boundaries():
    path.write_text(literal)
    code = subprocess.check_output([compiler, "emit-c", path])
    assert b" = list_reserve(" in code
    probe = b"""
#include <assert.h>
#include <stdlib.h>
static int requests;
static void *deny(size_t n) { ++requests; return NULL; }
#define malloc(n) deny(n)
#define realloc(p,n) deny(n)
#define main program
""" + code + b"""
#undef main
int main(void) {
    List empty = {0};
    List large = {NULL, INT64_MAX-1};
    assert(!list_reserve(empty,-1,8,1).store);
    assert(!list_reserve(empty,0,8,1).store);
    assert(!list_reserve(large,10,8,1).store);
    assert(!list_reserve(empty,INT64_MAX,8,1).store);
    assert(!list_reserve(empty,INT64_MAX,1,1).store);
    assert(!requests);
    assert(!list_reserve(empty,16,8,1).store);
    assert(requests == 1);
    Storage original = {1,1,1,8,1,0,0,NULL};
    List one = {&original,1};
    assert(list_reserve(one,16,8,1).store == &original);
    assert(original.capacity == 1 && requests == 2);
    original.refs = 2;
    assert(list_reserve(one,16,8,1).store == &original);
    assert(requests == 2);
}
"""
    exe = path.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "-x", "c", "-", "-o", exe], input=probe, check=True)
    run([exe], b"")


def pushes():
    path.write_text("""LEARN IT WELL CONVERT(XS: [float], FACTOR: float) [float]
    LIQUID METAL OUT: [float] = []
    REPEAT VALUE in XS
        OUT = list.append(OUT, VALUE * FACTOR - 0.5)
    TAKE IT BACK OUT

IT'S SHOWTIME
    STAY HERE RESULT = CONVERT(list.fill(4097, 3.0), 2.0)
    TALK TO THE HAND list.length(RESULT)
    TALK TO THE HAND RESULT[4096]
""")
    code = subprocess.check_output([compiler, "emit-c", path])
    push = b"static inline List list_push(List a, void *item, size_t width, int type) {"
    reserve = b"static List list_reserve(List a, int64_t count, size_t width, int type) {"
    assert code.count(push) == code.count(reserve) == 1
    code = code.replace(push, push + b" fputc(80,stderr);")
    exe = path.with_suffix("")
    for declined in (True, False):
        unit = code.replace(reserve, reserve + b" return a;") if declined else code
        subprocess.run(["cc", "-std=c17", "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                        "-x", "c", "-", "-o", exe], input=unit, check=True)
        p = subprocess.run([exe], capture_output=True, check=True, timeout=30)
        assert p.stdout == b"4097\n5.5\n", p
        assert p.stderr == (b"P"*4097 if declined else b""), (declined, len(p.stderr))


def compare(compilers):
    # A power of two crosses the previous geometric capacity by one item.
    path.write_text("""LEARN IT WELL SCALE(XS: [float], RATE: float) [float]
    LIQUID METAL YS: [float] = []
    REPEAT X in XS
        YS = list.append(YS, X * RATE + 1.0)
    TAKE IT BACK YS

IT'S SHOWTIME
    STAY HERE XS = list.fill(524288, 2.0)
    STAY HERE YS = SCALE(XS, 3.0)
    LIQUID METAL TOTAL = 0.0
    REPEAT Y in YS
        TOTAL += Y
    TALK TO THE HAND list.length(YS)
    TALK TO THE HAND TOTAL
""")
    expected = b"524288\n3670016\n"
    binaries = []
    for i, driver in enumerate(compilers):
        exe = path.with_name(f"scale{i}")
        run([driver, "build", path, "-o", exe, "--release"], b"")
        run([exe], expected)
        binaries.append(exe)
        code = subprocess.check_output([driver, "emit-c", path], text=True)
        unit = meter + code.replace("int main(void){", "int program(void){") + r"""
int main(void) {
    int rc = program();
    assert(!live);
    printf("%zu %zu\n",requests,peak);
    return rc;
}
"""
        probe = path.with_name("probe")
        subprocess.run(["cc", "-std=c17", "-O2", "-DARNIE_LIST_STATS", "-x", "c",
                        "-", "-o", probe], input=unit, text=True, check=True)
        p = subprocess.run([probe], capture_output=True, check=True, timeout=30)
        assert p.stdout.startswith(expected), p
        assert p.stderr == b"LIST copied_bytes=0 capacity_changes=%d\n" % (21 if not i else 2), p
        print(driver, "C bytes", len(code), "executable", exe.stat().st_size, "RSS", rss([exe]),
              "requests, peak", p.stdout[len(expected):].strip(), p.stderr.strip())
    samples = [[], []]
    for pair in range(9):
        for i in (pair % 2, 1 - pair % 2):
            samples[i].append(run([binaries[i]], expected))
    before, after = map(stats, samples)
    print("scale", before, after, "warning", slow(before, after))


with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "main.arn"
    compiler = sys.argv[-1]
    cases()
    boundaries()
    pushes()
    imported()
    if len(sys.argv) == 3:
        compare(sys.argv[1:])
