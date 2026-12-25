"""Compare bounded native recursion in direct calls, tasks and worker stripes."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
count = """LEARN IT WELL COUNT(N: int) int
    WHAT IF THIS IS A DREAM N == 0
        TAKE IT BACK 0
    TAKE IT BACK 1 + COUNT(N - 1)

"""
split = """    HE HAD TO SPLIT
        STAY HERE X = COUNT(2000000)
"""
# Independently stop at 64 KiB if the generated guard is missing.
probe = """
#include <pthread.h>
#include <stdint.h>
#include <stdlib.h>
static void emergency(void) {
    pthread_t t = pthread_self();
    uintptr_t bottom = (uintptr_t)pthread_get_stackaddr_np(t) - pthread_get_stacksize_np(t);
    if ((uintptr_t)__builtin_frame_address(0) < bottom + 65536) exit(77);
}
"""


def run(*args, status=0, trace=False):
    p = subprocess.run(args, cwd=root, capture_output=True, text=True, timeout=30,
                       env=dict(os.environ, ARNIE_TASK_TRACE="1" if trace else "0"))
    assert p.returncode == status, p
    return p


def generate(source):
    path.write_text(source)
    run(compiler, "fmt", path, "--check")
    return run(compiler, "emit-c", path).stdout


with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    path = root / "main.arn"
    for plain, mode in (("", []), ("", ["-DARNIE_DETERMINISTIC"]),
                        ("    TALK TO THE HAND COUNT(2000000)\n", [])):
        source = generate(count + "IT'S SHOWTIME\n" + plain + split + "    TALK TO THE HAND X\n")
        assert "restart: ;" in source
        (root / "main.c").write_text(probe + source.replace("restart: ;", "restart: emergency();"))
        run("cc", "-std=c17", "-O0", *mode, "main.c", "-o", "app")
        p = run("./app", status=1)
        assert p.stderr == "line 1: task stack exhausted\n" and not p.stdout, p

    # Dropping the last task also drops the shared stack helper.
    (root / "LIB").mkdir()
    (root / "LIB" / "count.arn").write_text("## Count steps.\nTURN IT ON " + count)
    prefix = """I HAVE DETAILED FILES LIB

LEARN IT WELL WRAP(N: int) int
    TAKE IT BACK LIB.COUNT(N)

IT'S SHOWTIME
"""
    for indent in ("    HE HAD TO SPLIT\n        ", "    # serial\n    "):
        path.write_text(prefix + indent + "STAY HERE X = WRAP(8)\n    TALK TO THE HAND X\n")
        run(compiler, "build", path, "-o", "app", "--cache", "cache", "--jobs", "2")
        assert run("./app").stdout == "8\n"

    for command, header, result in (
        ("test", "COME OVER AND FIND OUT", "NO FEAR X > 0"),
        ("bench", "LET'S KICK SOME ICE", "TAKE IT BACK X"),
    ):
        path.write_text(count + header + ' "depth"\n' + split + "    " + result + "\n")
        p = run(compiler, command, path, status=1)
        assert "trap: task stack exhausted" in p.stdout, p

    nested = """WHAT THE HELL ARE YOU RESULT
    OK(int)

LEARN IT WELL NEST(N: int) int
    HE HAD TO SPLIT
        STAY HERE VALUE = COUNT(N)
    TAKE IT BACK VALUE

LEARN IT WELL WORK(N: int) RESULT
    TAKE IT BACK RESULT.OK(COUNT(N))

LEARN IT WELL TAIL(N: int) int
    WHAT IF THIS IS A DREAM N == 0
        TAKE IT BACK 0
    TAKE IT BACK TAIL(N - 1)

IT'S SHOWTIME
    TALK TO THE HAND COUNT(12000)
    HE HAD TO SPLIT
        STAY HERE X = NEST(12000)
        STAY HERE Y = TAIL(2000000)
    TALK TO THE HAND X
    TALK TO THE HAND Y
    STAY HERE RESULTS = task.workers([12000], 1, WORK)
    TALK TO THE HAND RESULTS[0] == RESULT.OK(12000)
"""
    source = generate(count + nested)
    # Count attribute ownership and prevent a fallback joining an invalid thread.
    hook = """
#include <pthread.h>
#include <stdlib.h>
static int attempts, live;
static int init(pthread_attr_t *a) {
    ++attempts;
    if (FAIL == 1) return 1;
    if (pthread_attr_init(a)) abort();
    ++live;
    return 0;
}
static int set(pthread_attr_t *a, size_t n) {
    if (n != 8 * 1024 * 1024) abort();
    return FAIL == 2 || pthread_attr_setstacksize(a,n);
}
static int start(pthread_t *t, const pthread_attr_t *a, void *(*f)(void *), void *p) {
    return FAIL == 3 || pthread_create(t,a,f,p);
}
static int destroy(pthread_attr_t *a) {
    --live;
    return pthread_attr_destroy(a);
}
static void verify(void) {
    if (live || attempts != 3) abort();
}
#define pthread_attr_init init
#define pthread_attr_setstacksize set
#define pthread_create start
#define pthread_attr_destroy destroy
"""
    assert "int main(" in source
    pos = source.index("{", source.index("int main(")) + 1
    (root / "main.c").write_text(hook + source[:pos] + "atexit(verify);" + source[pos:])
    for fail in range(4):
        run("cc", "-std=c17", "-O0", f"-DFAIL={fail}", "main.c", "-o", "app")
        p = run("./app", trace=True)
        assert p.stdout == "12000\n12000\n0\nAFFIRMATIVE\n", p
        mode = "inline" if fail else "thread"
        assert p.stderr.count("call " + mode) == (3 if fail else 2), p
        assert "stripe " + mode in p.stderr and "call inline" in p.stderr, p
        assert p.stderr.count("task join ") == 4, p
