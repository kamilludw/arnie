"""Measure list allocator requests independently of logical growth counters."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
program = """DO IT LEARN IT WELL MARK(I: int) string
    TALK TO THE HAND I
    TAKE IT BACK "item-{I}"

IT'S SHOWTIME
    LIQUID METAL XS: [string] = []
    REPEAT list.length(XS) < 7
        XS = list.append(XS, MARK(list.length(XS)))
    XS = list.append(XS, XS[0])
    STAY HERE OLD = XS
    XS = list.put(XS, 0, XS[7])
    XS = XS[0..3]
    XS = list.append(XS, OLD[6])
    TALK TO THE HAND string.join(XS, "|")
    TALK TO THE HAND string.join(OLD, "|")
    LIQUID METAL COPY = [string.concat("a", "!"), "b", "c"]
    STAY HERE ORIGINAL = COPY
    LIQUID METAL CUT = COPY[0..1]
    COPY = list.put(COPY, 1, COPY[0])
    LIQUID METAL LITERAL = [string.concat("d", "!")]
    REPEAT list.length(COPY) < 9
        COPY = list.append(COPY, COPY[0])
    REPEAT list.length(CUT) < 9
        CUT = list.append(CUT, CUT[0])
    REPEAT list.length(LITERAL) < 9
        LITERAL = list.append(LITERAL, LITERAL[0])
    TALK TO THE HAND string.join(COPY, "|")
    TALK TO THE HAND string.join(CUT, "|")
    TALK TO THE HAND string.join(LITERAL, "|")
    TALK TO THE HAND string.join(ORIGINAL, "|")
"""
expected = b"0\n1\n2\n3\n4\n5\n6\nitem-0|item-1|item-2|item-6\n" \
           b"item-0|item-1|item-2|item-3|item-4|item-5|item-6|item-0\n"

expected += b"a!|a!|c|a!|a!|a!|a!|a!|a!\na!|a!|a!|a!|a!|a!|a!|a!|a!\n"
expected += b"d!|d!|d!|d!|d!|d!|d!|d!|d!\na!|b|c\n"

# The isolated integer loop holds only a header and a single item array.
prefix = r"""
#include <assert.h>
#include <stdlib.h>
static size_t calls, blocks, retained, last;
static void *allocate(size_t n) {
    ++calls;
    ++blocks;
    retained += n;
    last = n;
    return malloc(n);
}
static void *grow(void *p, size_t n) {
    ++calls;
    retained = retained - last + n;
    last = n;
    return realloc(p,n);
}
static void drop(void *p) {
    if (p) --blocks;
    free(p);
}
#define malloc allocate
#define realloc grow
#define free drop
#define main generated_main
"""
probe = r"""
#undef main
int main(void) {
    List a = {0};
    for (int64_t i=0; i<=128; ++i) {
        assert(a.length == i);
        if (i) {
            assert(blocks == 2 && a.store->used == (size_t)i);
            assert((uintptr_t)a.store->items % _Alignof(int64_t) == 0);
            assert(retained >= sizeof(Storage) + i*sizeof i);
            for (int64_t j=0; j<i; ++j) assert(((int64_t *)a.store->items)[j] == j);
        } else assert(!a.store && !blocks);
        if (i<=8 || i==15 || i==16 || i==128)
            fprintf(stderr,"%lld %zu %zu\n",(long long)i,calls,retained);
        if (i==128) break;
        List next = list_append(a,&i,sizeof i,0);
        arcList(a,0);
        a = next;
    }
    arcList(a,0);
    assert(!blocks);
    // A wide value gets no speculative extra slots.
    typedef struct { int64_t fields[8]; } Wide;
    Wide wide = {{17}};
    List one = list_append((List){0},&wide,sizeof wide,0);
    assert(last == sizeof wide && (uintptr_t)one.store->items % _Alignof(Wide) == 0);
    assert(((Wide *)one.store->items)->fields[0] == 17);
    arcList(one,0);
    assert(!blocks);
    // Even the sole owner of a short prefix must leave a hidden suffix alone.
    int64_t first = 1, second = 2, third = 3;
    List prefix = list_append((List){0},&first,sizeof first,0);
    List full = list_append(prefix,&second,sizeof second,0);
    assert(prefix.store == full.store);
    List fork = list_append(prefix,&third,sizeof third,0);
    assert(fork.store != full.store && ((int64_t *)full.store->items)[1] == second);
    arcList(full,0);
    List again = list_append(prefix,&third,sizeof third,0);
    assert(again.store != prefix.store && ((int64_t *)again.store->items)[1] == third);
    arcList(prefix,0);
    arcList(again,0);
    arcList(fork,0);
    assert(!blocks);
    int result = generated_main();
    assert(!blocks);
    return result;
}
"""

with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "list.arn"
    exe = path.with_suffix("")
    for expr, diagnostic in [('list.append([1], "x")', "E010"),
                             ('list.append([1])', "E021"),
                             ('list.append([1], MISSING)', "E007")]:
        path.write_text(f"IT'S SHOWTIME\n    STAY HERE _ = {expr}\n")
        bad = subprocess.run([compiler, "check", path], capture_output=True, text=True)
        assert bad.returncode == 1 and not bad.stdout and diagnostic in bad.stderr, bad
    path.write_text(program)
    assert subprocess.check_output([compiler, "fmt", path, "--stdout"]) == program.encode()
    subprocess.run([compiler, "fmt", path, "--check"], check=True)
    code = subprocess.check_output([compiler, "emit-c", path], text=True)
    subprocess.run(["cc", "-std=c17", "-DARNIE_ARC_STATS", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", "-x", "c", "-", "-o", exe],
                   input=prefix + code + probe, text=True, check=True)
    result = subprocess.run([exe], check=True, capture_output=True)
    assert result.stdout == expected, result
    *rows, arc = result.stderr.decode().splitlines()
    assert re.fullmatch(r"ARC allocations=\d+ live=0 live_bytes=0 retains=\d+ releases=\d+", arc), arc
    costs = [tuple(map(int, row.split())) for row in rows]
    print("length, allocator calls, retained bytes", costs)
    assert costs == [(0, 0, 0)] + [(n, 2, 104) for n in range(1, 8)] + [
        (8, 3, 168), (15, 3, 168), (16, 4, 296), (128, 7, 2088)]
