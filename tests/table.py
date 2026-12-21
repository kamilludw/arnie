"""Check scalar widths, shape and space limits in emitted C."""
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
program = r'''LEARN IT WELL RENDER(C: [string], R: [int], P: int, N: int) string?
    TAKE IT BACK string.table(C, R, P, N)

DO IT LEARN IT WELL CELLS() [string]
    TALK TO THE HAND "cells"
    TAKE IT BACK ["猫", "a", "é", "b", "", "c", "long"]

DO IT LEARN IT WELL ROWS() [int]
    TALK TO THE HAND "rows"
    TAKE IT BACK [2, 2, 0, 2, 1]

DO IT LEARN IT WELL TRACE(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

DO IT LEARN IT WELL SHOW(T: string?) void
    WHAT IF THIS IS A DREAM T != NO CHANCE
        TALK TO THE HAND string.quote(T)
    TAKE IT BACK

IT'S SHOWTIME
    SHOW(string.table(CELLS(), ROWS(), TRACE(2), TRACE(100)))
    SHOW(RENDER(["a", "b", "c", "abc", "d", "", "efg", "h"], [3, 2, 3], 1, 25))
    SHOW(RENDER([], [], 0, 0))
    SHOW(RENDER([], [0, 0], 1, 1))
    SHOW(RENDER(["", "", "x", ""], [2, 2], 0, 3))
    SHOW(RENDER(["猫"], [1], 1, 3))
    SHOW(RENDER([" A ", "B"], [2], 1, 5))
'''
expected = r'''cells
rows
2
100
"猫     a\né    b\n\n      c\nlong"
"a   b   c\nabc d\n    efg h"
""
"\n"
" \nx"
"猫"
" A  B"
'''
invalid = [
    '["x"], [0], 1, 10', '[], [1], 1, 10', '[], [-1], 1, 10',
    '[], [9223372036854775807], 1, 10', '[], [], -1, 10', '[], [], 0, -1',
    '["猫"], [1], 0, 2', '[], [0, 0], 0, 0', '["x", "y"], [2], 2, 3',
    '["", ""], [2], 9223372036854775807, 9223372036854775807',
    '["", ""], [2], 16777217, 9223372036854775807',
]
for control in [r'\0', r'\t', r'\r', r'\n', '\x1b', '\x1f', '\x7f', '\x80', '\x9f', '\u2028', '\u2029']:
    invalid.append(f'["ok", "a{control}b"], [2], 1, 100')
for args in invalid:
    program += f"    TALK TO THE HAND string.table({args}) == NO CHANCE\n"
    expected += "AFFIRMATIVE\n"

with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "table.arn"
    executable = path.with_suffix("")
    path.write_text(program)
    formatted = subprocess.check_output([compiler, "fmt", path, "--stdout"])
    path.write_bytes(formatted)
    subprocess.run([compiler, "fmt", path, "--check"], check=True)
    c = subprocess.check_output([compiler, "emit-c", path])
    subprocess.run(["cc", "-std=c17", "-O1", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", "-x", "c", "-", "-o", executable],
                   input=c, check=True)
    run = subprocess.run([executable], capture_output=True, check=True)
    assert run.stdout == expected.encode() and not run.stderr, run
    for args, message in [
        ("1, [], 0, 1", "E010: expected [string]"),
        ("[], 1, 0, 1", "E010: expected [int]"),
        ('[], [], "", 1', "E010: expected int"),
        ('[], [], 0, ""', "E010: expected int"),
        ("[], [], 0", "E021: missing built-in argument"),
        ("[], [], 0, 1, 2", "E021: expected"),
        ("[], [], 0, 1", "E010: check against NO CHANCE"),
    ]:
        path.write_text(f"IT'S SHOWTIME\n    TALK TO THE HAND string.length(string.table({args}))\n")
        bad = subprocess.run([compiler, "check", path], capture_output=True)
        assert bad.returncode == 1 and message.encode() in bad.stderr, bad

    if "--measure" in sys.argv:
        prelude = b"""
#include <stdlib.h>
#include <assert.h>
static size_t allocated;
static void *count_malloc(size_t n) {
    allocated += n;
    return malloc(n);
}
static void *count_calloc(size_t n, size_t w) {
    allocated += n*w;
    return calloc(n,w);
}
#define malloc count_malloc
#define calloc count_calloc
#define main program_main
"""
        probe = br"""
#undef main
int main(void) {
    static char data[16777216];
    static int64_t lengths[65536];
    static String *words[65536];
    String cell = {.bytes=data};
    memset(data,'x',sizeof data);
    Storage cells = {.items=(unsigned char *)words};
    Storage rows = {.items=(unsigned char *)lengths};
    for (size_t i=0; i<65536; ++i) {
        lengths[i] = 1;
        words[i] = &cell;
    }
    for (int i=0; i<2; ++i) {
        int64_t n = i ? 65536 : 1;
        cell.length = i ? 1 : sizeof data;
        size_t bytes = n*cell.length+n-1;
        allocated = 0;
        OptString t = text_table((List){&cells,n},(List){&rows,n},1,bytes,1,1,0,0);
        assert(t.present && t.value->length == bytes);
        for (size_t j=0; j<bytes; ++j)
            assert(t.value->bytes[j] == (i && j%2 ? 10 : 'x'));
        printf("%lld rows, %zu output bytes, %zu allocated\n",(long long)n,bytes,allocated);
        arc(t.value,0);
        assert(!arc_live);
    }
}
"""
        subprocess.run(["cc", "-std=c17", "-O2", "-x", "c", "-", "-o", executable],
                       input=prelude+c+probe, check=True)
        subprocess.run([executable], check=True)
