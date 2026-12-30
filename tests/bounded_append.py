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


with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "main.arn"
    compiler = sys.argv[-1]
    cases()
    boundaries()
