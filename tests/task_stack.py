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
    source = generate(count + "IT'S SHOWTIME\n" + split + "    TALK TO THE HAND X\n")
    assert "restart: ;" in source
    (root / "main.c").write_text(probe + source.replace("restart: ;", "restart: emergency();"))
    for mode in ([], ["-DARNIE_DETERMINISTIC"]):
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
