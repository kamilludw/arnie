"""Compare scheduler events with pthread identities, real launches and joins."""
from collections import Counter
import os
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
outcome = """\
WHAT THE HELL ARE YOU RESULT
    OK(int)
    BAD

"""
item = """\
LEARN IT WELL ITEM(N: int) RESULT
    WHAT IF THIS IS A DREAM N % 2 == 0
        TAKE IT BACK RESULT.BAD
    TAKE IT BACK RESULT.OK(N)

"""
nested = outcome + """\
LEARN IT WELL READ(XS: [string], LIMIT: int) (int, RESULT?)
    WHAT IF THIS IS A DREAM LIMIT < 0
        TAKE IT BACK 0, RESULT.BAD
    TAKE IT BACK string.length(XS[0]), NO CHANCE

LEARN IT WELL BRANCH(XS: [string], STOP: int) int
    HE HAD TO SPLIT
        STAY HERE A, E = READ(XS, STOP)
        STAY HERE B, F = READ(XS, 42)
    LIQUID METAL TOTAL = 0
    WHAT IF THIS IS A DREAM E == NO CHANCE
        TOTAL += A
    WHAT IF THIS IS A DREAM F == NO CHANCE
        TOTAL += B
    TAKE IT BACK TOTAL

""" + item + """\
LEARN IT WELL BATCH(N: int) int
    STAY HERE OUT = task.workers([1, 2, 3, 4], 4, ITEM)
    WHAT IF THIS IS A DREAM OUT == [RESULT.OK(1), RESULT.BAD, RESULT.OK(3), RESULT.BAD]
        TAKE IT BACK N
    TAKE IT BACK 0

IT'S SHOWTIME
    STAY HERE ROOT = task.deadline(10)
    STAY HERE STOP = task.child(ROOT, 3)
    YOU'RE FIRED STOP
    LIQUID METAL I = 0
    REPEAT I < 5
        HE HAD TO SPLIT
            STAY HERE X = BRANCH(["box{I}"], task.snapshot(STOP))
            STAY HERE Y = BATCH(I)
        TALK TO THE HAND X + Y
        I += 1
"""

saturated = outcome + item + """\
LEARN IT WELL BATCH(N: int) int
    STAY HERE OUT = task.workers([ITEMS], 32, ITEM)
    TAKE IT BACK list.length(OUT) + N

IT'S SHOWTIME
    LIQUID METAL I = 0
    REPEAT I < 3
        HE HAD TO SPLIT
            STAY HERE X = BATCH(I)
        TALK TO THE HAND X
        I += 1
""".replace("ITEMS", ", ".join(map(str, range(32))))

tree = """\
LEARN IT WELL COUNT(N: int) int
    WHAT IF THIS IS A DREAM N == 0
        TAKE IT BACK 1
    HE HAD TO SPLIT
        STAY HERE L = COUNT(N - 1)
        STAY HERE R = COUNT(N - 1)
    TAKE IT BACK L + R

IT'S SHOWTIME
    HE HAD TO SPLIT
        STAY HERE X = COUNT(7)
        STAY HERE Y = COUNT(7)
    TALK TO THE HAND X + Y
"""

probe = r"""
#include <pthread.h>
#include <stdio.h>
#include <stdatomic.h>
static _Atomic int attempts;
static int spawn(pthread_t *t, const pthread_attr_t *a, void *(*fn)(void *), void *p) {
    if (++attempts > LIMIT) return 1;
    int rc = pthread_create(t,a,fn,p);
    if (!rc) fprintf(stderr,"created\n");
    return rc;
}
static int reap(pthread_t t, void **p) {
    int rc = pthread_join(t,p);
    if (!rc) fprintf(stderr,"joined\n");
    return rc;
}
#define pthread_create spawn
#define pthread_join reap
"""


def compile_case(source, limit=1000, *flags):
    path.write_text(source)
    fmt = subprocess.check_output([compiler, "fmt", path, "--stdout"])
    path.write_bytes(fmt)
    subprocess.run([compiler, "fmt", path, "--check"], check=True)
    assert subprocess.check_output([compiler, "fmt", path, "--stdout"]) == fmt
    code = subprocess.check_output([compiler, "emit-c", path], text=True)
    marker = 'static void traceStart(TaskTrace t, const char *kind, const char *mode) {'
    assert code.count(marker) == 1
    code = code.replace(marker, marker + r' fprintf(stderr,"worker %zu %p\n",t.id,(void *)pthread_self());')
    subprocess.run(["cc", "-std=c17", "-pthread", "-O1", f"-DLIMIT={limit}", *flags,
                    "-x", "c", "-", "-o", exe], input=probe + code, text=True, check=True)


def check(expected):
    run = subprocess.run([exe], text=True, capture_output=True, check=True, timeout=20,
                         env=dict(os.environ, ARNIE_TASK_TRACE="1"))
    assert run.stdout == expected, run
    lines = run.stderr.splitlines()
    created = lines.count("created")
    assert created == lines.count("joined"), run
    workers, parents, finished, joined = {}, {}, set(), set()
    modes = Counter()
    siblings = {}
    for line in lines:
        if line in ("created", "joined"):
            continue
        if line.startswith("worker "):
            _, key, who = line.split()
            assert key not in workers
            workers[key] = who
            continue
        prefix, event, key, *fields = line.split()
        assert prefix == "task" and key in workers
        if event == "start":
            parent, kind, mode = fields
            assert key not in parents
            if parent != "0":
                assert parent in parents and parent not in finished
                assert (workers[key] == workers[parent]) == (mode == "inline"), run
            if mode == "thread":
                active = siblings.setdefault(parent, set())
                assert workers[key] not in active, run
                active.add(workers[key])
            parents[key] = parent
            modes[parent != "0", kind, mode] += 1
        elif event == "finish":
            assert key in parents and key not in finished
            assert all(k in joined for k, p in parents.items() if p == key)
            finished.add(key)
        else:
            assert event == "join" and key in finished - joined
            assert fields[0] == parents[key] and int(fields[1]) >= 0
            siblings.get(parents[key], set()).discard(workers[key])
            joined.add(key)
    assert workers.keys() == parents.keys() == finished == joined
    return created, modes


with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "main.arn"
    exe = path.with_suffix("")
    sums = "4\n5\n6\n7\n8\n"
    for sanitizer in ("thread", "address,undefined"):
        compile_case(nested, 1000, "-fsanitize=" + sanitizer, "-fno-sanitize-recover=all")
        created, modes = check(sums)
        assert modes == {(False, "call", "thread"): 10, (True, "call", "thread"): 10,
                         (True, "stripe", "thread"): 20}, modes
        assert 4 <= created <= 10, created

    for limit, flags in [(0, []), (1000, ["-DARNIE_DETERMINISTIC"])]:
        compile_case(nested, limit, *flags)
        assert check(sums) == (0, {(False, "call", "inline"): 10, (True, "call", "inline"): 10,
                                   (True, "stripe", "inline"): 20})

    # The parent holds one slot until all 32 stripes finish. The last must
    # progress on the parent. Limit successful launches to test partial fallback.
    for limit in (2, 1000):
        compile_case(saturated, limit, "-fsanitize=thread")
        created, modes = check("32\n33\n34\n")
        if limit == 2:
            assert created == 2 and modes[True, "stripe", "inline"] > 0, modes
            assert modes[True, "stripe", "thread"] > 0, modes
        else:
            assert created <= 33, created
            assert modes == {(False, "call", "thread"): 3, (True, "stripe", "thread"): 93,
                             (True, "stripe", "inline"): 3}, modes

    # At limited capacity the same two workers may each become a parent.
    compile_case(tree, 4, "-fsanitize=thread")
    created, modes = check("256\n")
    assert created == 4 and sum(modes.values()) == 510, modes
    assert modes[True, "call", "inline"] and modes[True, "call", "thread"], modes

    # Exit from a pooled worker must never try to join itself or its parent.
    compile_case(nested.replace("TAKE IT BACK 0, RESULT.BAD", 'trap("stopped")'))
    failure = subprocess.run([exe], text=True, capture_output=True, timeout=15,
                             env=dict(os.environ, ARNIE_TASK_TRACE="0"))
    assert failure.returncode == 1 and not failure.stdout, failure
    assert failure.stderr.count("trap: stopped\n") == 1, failure
