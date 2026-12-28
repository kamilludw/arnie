"""Check user-visible ownership and the bytes requested by each native operation."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile


program = r'''LEARN IT WELL LABEL(S: string) string
    TAKE IT BACK string.join([string.trim(string.replace(S, "?", "!"))], ",")

LEARN IT WELL WHOLE(B: bytes) bytes
    TAKE IT BACK bytes.slice(B, 0, bytes.length(B))

DO IT LEARN IT WELL MARK(N: int, S: string) string
    TALK TO THE HAND N
    TAKE IT BACK string.concat(S, "")

IT'S SHOWTIME
    STAY HERE A = LABEL(string.concat("é\0", "🦋"))
    TALK TO THE HAND A
    TALK TO THE HAND string.replace(MARK(1, A), MARK(2, "é\0"), MARK(3, "é\0"))
    TALK TO THE HAND string.join([MARK(4, A)], MARK(5, "ignored"))
    TALK TO THE HAND string.replace(A, "é\0🦋", "é\0x")
    TALK TO THE HAND string.replace(A, "", ".")
    TALK TO THE HAND string.trim(" \t\0 \t")
    TALK TO THE HAND string.join([], ",")
    TALK TO THE HAND string.join([A, A], "|")
    LIQUID METAL B = bytes.encode(string.concat("é", "\0🦋"))
    STAY HERE SNAP = WHOLE(B)
    STAY HERE NEXT = bytes.writeBE(B, 0, 1, 65)
    WHAT IF THIS IS A DREAM NEXT != NO CHANCE
        B = NEXT
    TALK TO THE HAND bytes.at(B, 0)
    TALK TO THE HAND bytes.at(SNAP, 0)
    TALK TO THE HAND string.decode(bytes.slice(SNAP, 0, 1)) == NO CHANCE
    TALK TO THE HAND A
    TALK TO THE HAND string.split(string.concat("é", "a"), ",")[0]
    TALK TO THE HAND string.cut(string.concat("é", "b"), "")[1]
    TALK TO THE HAND string.fields(string.concat("é", "c"))[0]
    TALK TO THE HAND string.graphemes(string.concat("e", "́"))[0]
    TALK TO THE HAND bytes.length(bytes.split(WHOLE(bytes.fromInt(0)), bytes.fromInt(1))[0])
'''
s = "é\0🦋"
expected = "\n".join([s, "1", "2", "3", s, "4", "5", s, "é\0x", ".é.\0.🦋.", "\0", "",
                      s + "|" + s, "65", "195", "AFFIRMATIVE", s, "éa", "éb", "éc", "é", "1", ""]).encode()

# Include temporary Part arrays. Exclude prebuilt operands and list construction.
prefix = r"""
#include <stdlib.h>
static size_t requested;
static void *measure(size_t size) {
    requested += size;
    return malloc(size);
}
#define malloc measure
#define main application
"""
probe = r"""
#undef main
#include <assert.h>
#define CHECK(expr) do { \
    requested = 0; \
    String *result = (expr); \
    printf("%zu ",requested); \
    arc(result,0); \
} while (0)
int main(void) {
    String missing = {.bytes="?",.length=1}, x = {.bytes="x",.length=1};
    String a = {.bytes="é\0",.length=3}, b = {.bytes="é\0",.length=3};
    String empty = {.bytes=""}, padded = {.bytes=" x ",.length=3};
    String *s = concat(&a,&x,1,1,0,0);
    List one = list_append((List){0},&s,sizeof s,TEXT_STRING);
    List two = list_append(one,&s,sizeof s,TEXT_STRING);
    CHECK(text_replace(s,&missing,&x,1,1,0,0));
    CHECK(text_replace(s,&a,&b,1,1,0,0));
    CHECK(text_replace(s,&empty,&empty,1,1,0,0));
    CHECK(text_trim(s,1,1,0,0));
    CHECK(text_join(one,&x,1,1,0,0));
    CHECK(slice(s,0,4,1,1,1,0,0));
    CHECK(slice(&empty,0,0,1,1,1,0,0));
    CHECK(text_replace(s,&a,&x,1,1,0,0));
    CHECK(text_trim(&padded,1,1,0,0));
    CHECK(slice(s,0,1,1,1,1,0,0));
    CHECK(text_join(two,&x,1,1,0,0));
    arcList(two,0);
    arcList(one,0);
    arc(s,0);
    return arc_report();
}
"""


def run(*args):
    p = subprocess.run(args, capture_output=True)
    assert p.returncode == 0 and not p.stderr, p
    return p.stdout


def execute(code, output=None):
    unit.write_bytes(code.encode())
    run("cc", "-std=c17", "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
        "-DARNIE_ARC_STATS", unit, "-o", exe)
    p = subprocess.run([exe], capture_output=True)
    assert p.returncode == 0 and (output is None or p.stdout == output), p
    counts = re.fullmatch(rb"ARC allocations=(\d+) live=0 live_bytes=0 retains=(\d+) releases=(\d+)\n",
                          p.stderr)
    assert counts, p
    allocations, retains, releases = map(int, counts.groups())
    assert allocations + retains == releases, p
    return p.stdout


with tempfile.TemporaryDirectory() as directory:
    src = Path(directory) / "text.arn"
    unit, exe = src.with_suffix(".c"), src.with_suffix("")
    compiler = sys.argv[1]
    src.write_text(program)
    src.write_bytes(run(compiler, "fmt", src, "--stdout"))
    run(compiler, "fmt", src, "--check")
    assert run(compiler, "fmt", src, "--stdout") == src.read_bytes()
    code = run(compiler, "emit-c", src).decode()
    assert code == run(compiler, "emit-c", src).decode()
    execute(code, expected)
    for expr, error in [('string.trim(0)', 'E010'), ('string.join([1], ",")', 'E010'),
                        ('bytes.slice(bytes.fromInt(1), 1, 0)', 'byte range out of bounds')]:
        src.write_text(f"IT'S SHOWTIME\n    STAY HERE _ = {expr}\n")
        p = subprocess.run([compiler, "run", src], capture_output=True)
        assert p.returncode == 1 and not p.stdout and error.encode() in p.stderr, p
    sizes = list(map(int, execute(prefix + code + probe).split()))
    # 72-byte ARC headers plus payload and terminator. Replace and join also
    # request three 16-byte spans for the changed examples.
    assert sizes == [0] * 7 + [123, 74, 74, 130], sizes
