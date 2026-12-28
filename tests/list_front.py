"""Exercise private and observed list suffixes in both native drivers."""
from pathlib import Path
import subprocess
import sys
import tempfile


def run(*args, status=0, **kwargs):
    p = subprocess.run(args, capture_output=True, timeout=60, **kwargs)
    assert p.returncode == status, p
    return p


def emit(program, command="emit-c"):
    source.write_text(program)
    assert run(compiler, "fmt", source, "--stdout").stdout == source.read_bytes()
    run(compiler, "fmt", source, "--check")
    code = run(compiler, command, source).stdout
    assert code == run(compiler, command, source).stdout
    return code


def execute(code, *flags):
    run("cc", "-std=c17", "-DARNIE_ARC_STATS", "-fsanitize=address,undefined",
        "-fno-sanitize-recover=all", *flags, "-x", "c", "-", "-o", exe, input=code)
    return run(exe)


program = """DO IT LEARN IT WELL MARK(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

IT'S SHOWTIME
    LIQUID METAL XS = ["a", string.concat("b", "!"), "c", "d"]
    XS = XS[MARK(1)..MARK(4)]
    STAY HERE KEEP = XS[0..2]
    STAY HERE BEFORE = XS
    XS = XS[1..3]
    XS = list.append(XS, XS[0])
    TALK TO THE HAND BEFORE[0]
    TALK TO THE HAND KEEP[1]
    REPEAT X in XS
        TALK TO THE HAND X
        XS = XS[1..list.length(XS)]
    TALK TO THE HAND list.length(XS)
    XS = list.append(XS, BEFORE[0])
    TALK TO THE HAND XS[0]
"""
managed = """LEARN IT WELL LOAD() [int]
    LIQUID METAL XS = [1, 2, 3]
    XS = XS[1..3]
    TAKE IT BACK XS

IT'S SHOWTIME
    TALK TO THE HAND LOAD()[0]
    TALK TO THE HAND LOAD()[0]
    LIQUID METAL XS = [string.concat("a", "!"), string.concat("b", "!"), "c"]
    STAY HERE FIRST = XS[0]
    XS = XS[1..3]
    XS = list.append(XS, XS[0])
    XS = list.put(XS, 1, FIRST)
    TALK TO THE HAND string.join(XS, ",")
    XS = XS[1..3]
    STAY HERE OLD = XS
    XS = list.append(XS, FIRST)
    TALK TO THE HAND string.join(XS, ",")
    TALK TO THE HAND string.join(OLD, ",")
    LIQUID METAL HEAP = [99, 98, 97, 10, 0]
    HEAP = HEAP[3..5]
    HEAP = priority.push(HEAP, 7, 3)
    TALK TO THE HAND HEAP[2]
"""

# Measure requested bytes, including the storage header and allocator reserve.
prefix = rb"""
#include <stddef.h>
#include <stdlib.h>
#include <assert.h>
static size_t live;
static void *request(size_t n) {
    max_align_t *p = malloc(sizeof *p + n);
    assert(p);
    *(size_t *)p = n;
    live += n;
    return p+1;
}
static void drop(void *p) {
    if (!p) return;
    max_align_t *base = (max_align_t *)p-1;
    live -= *(size_t *)base;
    free(base);
}
static void *resize(void *p, size_t n) {
    if (!p) return request(n);
    max_align_t *base = (max_align_t *)p-1;
    live -= *(size_t *)base;
    base = realloc(base,sizeof *base + n);
    assert(base);
    *(size_t *)base = n;
    live += n;
    return base+1;
}
#define malloc request
#define free drop
#define realloc resize
#define main app
"""
probe = rb"""
#undef main
static List cut(List a, int64_t lo, int64_t hi) {
    List next = list_reassign(a,lo,hi);
    arcList(a,0);
    return next;
}
static int64_t get(List a, int64_t i) {
    assert(i >= 0 && i < a.length);
    return ((int64_t *)a.store->items)[i];
}
int main(void) {
    List words = {0};
    for (int i=0; i<8; ++i) {
        String *word = from_int(i,0,0,0,0);
        words = list_extend(words,&word,sizeof word,2,1);
        arc(word,0);
    }
    for (int i=0; i<8; ++i) {
        assert(arc_live == (size_t)(8-i));
        assert((*(String **)words.store->items)->bytes[0] == '0'+i);
        words = cut(words,1,words.length);
    }
    assert(!arc_live && !arc_bytes);
    arcList(words,0);
    assert(!live);

    int64_t zero = 0;
    list_copied_bytes = list_capacity_changes = 0;
    List a = list_fill(64,&zero,sizeof zero,0);
    for (int64_t i=0; i<64; ++i) a = cut(a,1,a.length);
    printf("drain %zu %zu %zu\n",list_copied_bytes,list_capacity_changes,live);
    for (int64_t i=0; i<64; ++i) a = list_extend(a,&i,sizeof i,0,1);
    printf("refill %zu %zu %zu\n",list_copied_bytes,list_capacity_changes,live);
    list_copied_bytes = list_capacity_changes = 0;
    for (int64_t i=64; i<1088; ++i) {
        assert(get(a,0) == i-64);
        a = cut(a,1,a.length);
        a = list_extend(a,&i,sizeof i,0,1);
        assert(a.length == 64 && get(a,63) == i);
    }
    for (int i=0; i<64; ++i) assert(get(a,i) == 1024+i);
    printf("rotate %zu %zu %zu\n",list_copied_bytes,list_capacity_changes,live);
    a = cut(a,1,64);
    a = cut(a,0,13);
    for (int64_t i=13; i<300; ++i) a = list_extend(a,&i,sizeof i,0,1);
    for (int i=0; i<300; ++i) assert(get(a,i) == (i<13 ? 1025+i : i));
    arcList(a,0);
    assert(!live);

    // An extension can leave initialized slots behind a sole visible owner.
    a = list_fill(8,&zero,sizeof zero,0);
    a = cut(a,1,8);
    a = cut(a,0,4);
    List longer = list_append(a,&zero,sizeof zero,0);
    assert(a.store == longer.store);
    arcList(longer,0);
    Storage *old = a.store;
    List shorter = list_reassign(a,1,4);
    assert(shorter.store != old && old->used == 5);
    arcList(a,0);
    arcList(shorter,0);
    assert(!live);
}
"""

compiler = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as folder:
    source = Path(folder) / "front.arn"
    exe = source.with_suffix("")
    for command in (["emit-c", "emit-ir"] if compiler.name == "arnie" else ["emit-c"]):
        p = execute(emit(program, command))
        assert p.stdout == b"1\n4\nb!\nc\nc\nd\nc\n0\nb!\n", p
        assert b" live=0 live_bytes=0 " in p.stderr, p
    p = execute(emit(managed))
    assert p.stdout == b"2\n2\nb!,a!,b!\na!,b!,a!\na!,b!\n7\n", p
    assert b" live=0 live_bytes=0 " in p.stderr, p
    for bad, diagnostic in [("NEGATIVE..1", b"E010"), ("1..", b"E004"), ("X..1", b"E007")]:
        source.write_text(program.replace("MARK(1)..MARK(4)", bad))
        p = run(compiler, "check", source, status=1)
        assert diagnostic in p.stderr, p
    source.write_text("IT'S SHOWTIME\n    LIQUID METAL XS: [int] = []\n    XS = XS[1..0]\n")
    p = run(compiler, "run", source, status=1)
    assert not p.stdout and p.stderr == b"line 3: list range out of bounds\n", p
    code = emit("IT'S SHOWTIME\n    TALK TO THE HAND list.length([1])\n")
    p = execute(prefix + code + probe, "-DARNIE_LIST_STATS")
    assert not p.stderr, p
    print(p.stdout.decode(), end="")
    assert p.stdout.splitlines() == [b"drain 0 1 560", b"refill 0 1 560", b"rotate 8064 1 1064"]
