"""Observe host requests, peak bytes and bytes held after the last loop release."""
from pathlib import Path
import os
import re
import subprocess
import sys
import tempfile

# Aligned, exact-size allocations. Measure realloc as one replacement.
meter = r"""
#include <assert.h>
#include <stddef.h>
#include <stdatomic.h>
#include <stdlib.h>
#include <string.h>
static _Atomic size_t requests, live, peak;
static void *request(void *p, size_t n) {
    max_align_t *base = p ? (max_align_t *)p-1 : NULL;
    if (base) live -= *(size_t *)base;
    base = realloc(base,sizeof *base+n);
    assert(base);
    *(size_t *)base = n;
    ++requests;
    size_t total = atomic_fetch_add(&live,n)+n;
    size_t seen = peak;
    while (total > seen && !atomic_compare_exchange_weak(&peak,&seen,total)) {}
    return base+1;
}
static void drop(void *p) {
    if (!p) return;
    max_align_t *base = (max_align_t *)p-1;
    live -= *(size_t *)base;
    free(base);
}
#define malloc(n) request(NULL,n)
#define calloc(n,w) memset(request(NULL,(n)*(w)),0,(n)*(w))
#define realloc(p,n) request(p,n)
#define free drop
"""

cases = {
    "string": ("    TAKE IT BACK string.length(string.fromInt(9 + I % 2))", 3),
    "list": ("""    STAY HERE XS = list.fill(1 + I % 2 * 8, I)
    TAKE IT BACK list.length(XS)""", 10),
    "map": ("""    WHAT IF THIS IS A DREAM I % 2 == 0
        STAY HERE M = {I: I}
        TAKE IT BACK map.length(M)
    STAY HERE M = {I: I, 1: 2, 2: 3, 3: 4, 4: 5}
    TAKE IT BACK map.length(M)""", 6),
}


def fixture(name, n):
    body, pair = cases[name]
    return f"""LEARN IT WELL SAMPLE(I: int) int
{body}

IT'S SHOWTIME
    LIQUID METAL TOTAL = 0
    LIQUID METAL I = 0
    REPEAT I < {n}
        TOTAL += SAMPLE(I + 10)
        I += 1
    TALK TO THE HAND TOTAL
""", f"{pair * (n // 2)}\n".encode()


def measure(compiler, path, expected):
    code = subprocess.check_output([compiler, "emit-c", path], text=True)
    marker = "puts(decimal("
    assert code.count(marker) == 1
    code = code.replace(marker, 'printf("%zu %zu %zu\\n",requests,peak,live);' + marker)
    code = code.replace("int main(void){", "int program(void){")
    exe = path.with_suffix("")
    unit = meter + code + "int main(void){int rc=program();assert(!live);return rc;}\n"
    subprocess.run(["cc", "-std=c17", "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "-x", "c", "-", "-o", exe], input=unit, text=True, check=True)
    p = subprocess.run([exe], capture_output=True, check=True)
    row, output = p.stdout.split(b"\n", 1)
    assert output == expected and not p.stderr, p
    return tuple(map(int, row.split()))


tasks = r"""LEARN IT WELL PACK(NAME: string, N: int) int
    LIQUID METAL I = 0
    REPEAT I < 32
        STAY HERE S = string.fromInt(I)
        STAY HERE M = {I: S}
        I += map.length(M)
    STAY HERE XS = [NAME, string.fromInt(N)]
    TAKE IT BACK string.length(XS[0]) + string.length(XS[1])

IT'S SHOWTIME
    STAY HERE NAME = string.concat("A", "\0B")
    LIQUID METAL I = 0
    REPEAT I < 3
        HE HAD TO SPLIT
            STAY HERE LEFT = PACK(NAME, 9)
            STAY HERE RIGHT = PACK(NAME, 10)
        TALK TO THE HAND LEFT
        TALK TO THE HAND RIGHT
        I += 1
    TALK TO THE HAND NAME
"""


def boundaries(compiler, path):
    path.write_text("IT'S SHOWTIME\n    TALK TO THE HAND 1\n")
    code = subprocess.check_output([compiler, "emit-c", path], text=True)
    # Exercise all sizes twice during main, with two simultaneous owners per size.
    probe = r"""
    static char payload[1048576];
    memset(payload,42,sizeof payload);
    for (size_t pass=0; pass<2; pass++) {
        for (size_t n=0; n<=72; ++n) {
            Part p = {payload,n};
            String *s = build_string(&p,1,1,1,0,1);
            String *t = build_string(&p,1,1,1,0,1);
            assert(s != t && s->length == n && !memcmp(s->bytes,payload,n) && !s->bytes[n]);
            arc(s,0);
            arc(t,0);
        }
        printf("%zu %zu\n",requests,live);
    }
    size_t before = requests;
    for (size_t i=0; i<2; i++) {
        Part p = {payload,sizeof payload};
        String *large = build_string(&p,1,1,1,0,1);
        assert(!memcmp(large->bytes,payload,sizeof payload) && !large->bytes[sizeof payload]);
        arc(large,0);
        String *a = join_strings((&(Part){payload,3}),1,16);
        String *b = append_bytes(a,a,1,1,0,1);
        assert(a == b && a->length == 6);
        arc(a,0);
        arc(b,0);
    }
    printf("%zu %zu\n",requests-before,live);
"""
    assert code.count("puts(decimal(") == 1
    code = code.replace("puts(decimal(", probe + "puts(decimal(")
    unit = meter + code.replace("int main(void){", "int program(void){") + """
int main(void){int rc=program();assert(!live);return rc;}
"""
    exe = path.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "-x", "c", "-", "-o", exe], input=unit, text=True, check=True)
    p = subprocess.run([exe], capture_output=True, check=True)
    assert p.stdout == b"146 4356\n220 4356\n4 4356\n1\n" and not p.stderr, p


def ownership(compiler, path):
    path.write_text(tasks)
    code = subprocess.check_output([compiler, "emit-c", path], text=True)
    assert code == subprocess.check_output([compiler, "emit-c", path], text=True)
    unit = meter + code.replace("int main(void){", "int program(void){") + r"""
static String *shared;
static void *produce(void *arg) {
    shared = from_int(42,1,1,0,1);
    return NULL;
}
static void *consume(void *arg) {
    assert(shared->length == 2 && !memcmp(shared->bytes,"42",3));
    arc(shared,0);
    for (int i=0; i<64; ++i) arc(from_int(43,1,1,0,1),0);
    return NULL;
}
int main(void) {
    int rc = program();
    assert(!live);
    Task tasks[] = {{.fn=produce},{.fn=consume}};
    for (int i=0; i<2; ++i) {
        pthread_t thread;
        assert(!pthread_create(&thread,NULL,threadCall,tasks+i));
        assert(!pthread_join(thread,NULL));
    }
    assert(!live);
    printf("%zu\n",requests);
    return rc;
}
"""
    exe = path.with_suffix("")
    for flags in ([], ["-DARNIE_ARC_STATS"]):
        subprocess.run(["cc", "-std=c17", "-pthread", "-fsanitize=address,undefined",
                        "-fno-sanitize-recover=all", *flags, "-x", "c", "-", "-o", exe],
                       input=unit, text=True, check=True)
        p = subprocess.run([exe], capture_output=True, env=dict(os.environ, ARNIE_TASK_TRACE="1"))
        assert p.returncode == 0 and p.stdout.startswith(b"4\n5\n" * 3 + b"A\0B\n"), p
        assert p.stderr.count(b" call inline\n" if flags else b" call thread\n") == 6, p
        if flags:
            m = re.search(rb"ARC allocations=(\d+) live=0 live_bytes=0 retains=(\d+) releases=(\d+)\n", p.stderr)
            assert m, p
            allocated, retained, released = map(int, m.groups())
            assert allocated == 199 and allocated + retained == released, p
        else:
            print("threaded requests", int(p.stdout.splitlines()[-1]))
            assert int(p.stdout.splitlines()[-1]) <= 650, p


def checks(compiler, path):
    for source, error in [
        ("IT'S SHOWTIME\n    STAY HERE M = {1: 3}\n    TALK TO THE HAND M[1] + 1\n", b"E010: check against NO CHANCE"),
        ("LEARN IT WELL SHOW() int\n    TALK TO THE HAND 1\n    TAKE IT BACK 1\n\nIT'S SHOWTIME\n    TALK TO THE HAND SHOW()\n", b"E018"),
        ("IT'S SHOWTIME\n    STAY HERE bad = 3\n", b"E004"),
    ]:
        path.write_text(source)
        p = subprocess.run([compiler, "check", path], capture_output=True)
        assert p.returncode == 1 and not p.stdout and error in p.stderr, p
    n = 128
    rows = {}
    for name in cases:
        source, expected = fixture(name, n)
        path.write_text(source)
        assert subprocess.check_output([compiler, "fmt", path, "--stdout"]) == path.read_bytes()
        subprocess.run([compiler, "fmt", path, "--check"], check=True)
        rows[name] = measure(compiler, path, expected)
    print("requests, peak, retained", rows)
    boundaries(compiler, path)
    ownership(compiler, path)
    assert rows["string"] == (2, 53, 53)
    assert rows["list"] == (n + 1, 120, 48)
    assert rows["map"] == (5 * n, 384, 0)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as root:
        checks(sys.argv[1], Path(root) / "main.arn")
