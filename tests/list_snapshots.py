"""Keep every version, count live storage, fork prefixes and race appenders."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def run(*args, status=0, **kwargs):
    p = subprocess.run(args, capture_output=True, timeout=60, **kwargs)
    assert p.returncode == status, p
    return p


def clean(*args):
    p = run(*args)
    assert not p.stderr, p
    return p.stdout


def emit(program):
    path.write_text(program)
    assert clean(compiler, "fmt", path, "--stdout") == path.read_bytes()
    clean(compiler, "fmt", path, "--check")
    code = clean(compiler, "emit-c", path)
    assert code == clean(compiler, "emit-c", path)
    return code


def build(code, *flags):
    p = run("cc", "-std=c17", "-pthread", "-fsanitize=address,undefined",
            "-fno-sanitize-recover=all", *flags, "-x", "c", "-", "-o", exe, input=code)
    assert not p.stderr, p


# Count requested storage bytes, including the header and small-list reserve.
# Keep an extra owner while replacing the current version with each append.
probe = rb"""
#undef main
#include <assert.h>
int main(void) {
    List versions[1025] = {0};
    List current = {0};
    size_t retained = 0;
    for (int64_t i=0; i<1024; ++i) {
        current = list_extend(current,&i,sizeof i,0,1);
        versions[i+1] = current;
        arcList(current,1);
        Storage *s = current.store;
        if (s != versions[i].store)
            retained += sizeof *s + list_slots(s->capacity,s->width)*s->width;
        if (i>=127 && !(i & (i+1)))
            printf("%lld %zu %zu\n",(long long)i+1,retained,list_copied_bytes);
    }
    arcList(current,0);
    for (int i=1; i<=1024; ++i) {
        List a = versions[i];
        assert(a.length == i);
        for (int j=0; j<i; ++j) assert(((int64_t *)a.store->items)[j] == j);
    }
    int64_t value = -1;
    List fork = list_append(versions[513],&value,sizeof value,0);
    assert(fork.length == 514 && ((int64_t *)fork.store->items)[513] == -1);
    assert(((int64_t *)versions[514].store->items)[513] == 513);
    arcList(fork,0);
    for (int i=1024; i>0; --i) {
        List a = versions[i];
        assert(((int64_t *)a.store->items)[i-1] == i-1);
        arcList(a,0);
    }
}
"""

tasks = """LEARN IT WELL ADD(XS: [string], X: string) bool
    STAY HERE RESULT = list.append(XS, X)
    TAKE IT BACK RESULT[4] == X

LEARN IT WELL READ(XS: [string]) bool
    TAKE IT BACK string.join(XS, "") == "abc!d"

IT'S SHOWTIME
    STAY HERE SEED = ["a", "b", string.concat("c", "!")]
    STAY HERE ALIAS = SEED
    STAY HERE XS = list.append(SEED, "d")
    HE HAD TO SPLIT
        STAY HERE A = ADD(XS, string.concat("e", "!"))
        STAY HERE B = ADD(XS, string.concat("f", "!"))
        STAY HERE C = READ(XS)
    TALK TO THE HAND list.length(ALIAS)
    TALK TO THE HAND C
    TALK TO THE HAND A
    TALK TO THE HAND B
    LIQUID METAL YS = XS
    YS = list.append(YS, YS[2])
    YS = list.put(YS, 0, YS[4])
    TALK TO THE HAND string.join(YS, "")
    TALK TO THE HAND READ(XS)
"""

compiler = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "snapshots.arn"
    exe = path.with_suffix("")
    body = emit(tasks)
    for mode in ("thread", "inline"):
        flags = [] if mode == "thread" else ["-DARNIE_ARC_STATS"]
        build(body, *flags)
        for _ in range(8 if mode == "thread" else 1):
            p = run(exe, env=dict(os.environ, ARNIE_TASK_TRACE="1"))
            assert p.stdout == b"3\nAFFIRMATIVE\nAFFIRMATIVE\nAFFIRMATIVE\nc!bc!dc!\nAFFIRMATIVE\n", p
            assert p.stderr.count(f" call {mode}\n".encode()) == 3, p
            if mode == "inline":
                assert b" live=0 live_bytes=0 " in p.stderr, p
    path.write_text(tasks.replace("YS, YS[2]", "YS, 9"))
    assert b"E010: wrong element type" in run(compiler, "check", path, status=1).stderr
    path.write_text(tasks + "    TALK TO THE HAND XS[4]\n")
    assert b"list range out of bounds" in run(compiler, "run", path, status=1).stderr

    code = emit("IT'S SHOWTIME\n    TALK TO THE HAND list.length([1])\n")
    build(b"#define main app\n" + code + probe, "-DARNIE_LIST_STATS")
    rows = [tuple(map(int, line.split())) for line in clean(exe).splitlines()]
    print("versions, retained bytes, copied bytes", rows)
    # Statistics may be enabled during threaded execution without ARC tracing.
    build(body + b"""
#define ATOMIC_SIZE(ptr) _Generic((ptr), _Atomic size_t *: 1, default: 0)
_Static_assert(ATOMIC_SIZE(&((Storage *)0)->used), "unprotected tail");
_Static_assert(ATOMIC_SIZE(&list_capacity_changes), "unprotected growth");
_Static_assert(ATOMIC_SIZE(&list_copied_bytes), "unprotected copy count");
""", "-DARNIE_LIST_STATS")

    assert [n for n, _, _ in rows] == [128, 256, 512, 1024]
    for n, retained, copied in rows:
        assert retained <= 40*n and copied <= 16*n, rows
