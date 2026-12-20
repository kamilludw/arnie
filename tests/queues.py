"""Native queue ownership, shutdown, backpressure and diagnostic checks."""
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
source = """LEARN IT WELL FIRST(XS: [int]) int?
    STAY HERE Q = task.queue(XS, 1)
    TAKE IT BACK task.receive(Q)

IT'S SHOWTIME
    LIQUID METAL XS = [1, 2, 3]
    STAY HERE Q = task.queue(XS, 1)
    XS = list.append(XS, 4)
    STAY HERE A = FIRST(XS)
    WHAT IF THIS IS A DREAM A != NO CHANCE
        TALK TO THE HAND A
    task.close(Q)
    task.close(Q)
    TALK TO THE HAND task.receive(Q) == NO CHANCE
    STAY HERE B = task.queue([NEGATIVE, AFFIRMATIVE], 1024)
    STAY HERE X = task.receive(B)
    STAY HERE Y = task.receive(B)
    WHAT IF THIS IS A DREAM X != NO CHANCE
        TALK TO THE HAND X
    WHAT IF THIS IS A DREAM Y != NO CHANCE
        TALK TO THE HAND Y
    TALK TO THE HAND task.receive(B) == NO CHANCE
    TALK TO THE HAND task.receive(B) == NO CHANCE
    STAY HERE SNAP = task.queue(XS, 2)
    XS = list.append(XS, 5)
    REPEAT AFFIRMATIVE
        STAY HERE ITEM = task.receive(SNAP)
        WHAT IF THIS IS A DREAM ITEM == NO CHANCE
            ABORT MISSION
        TALK TO THE HAND ITEM
    STAY HERE EMPTY: [int] = []
    TALK TO THE HAND FIRST(EMPTY) == NO CHANCE
"""

# For each capacity-one producer force a full-queue wait before letting
# the receiver run. A synchronous implementation times out or misses joins.
probe = """
#include <pthread.h>
#include <stdlib.h>
#include <stdatomic.h>
#include <sched.h>
static atomic_int blocked;
static int launched, joined;
static void verify(void) {
    if (launched != 4 || joined != launched) abort();
}
static int start(pthread_t *t, const pthread_attr_t *a, void *(*fn)(void *), void *p) {
    if (!launched && atexit(verify)) abort();
    blocked = 0;
    if (pthread_create(t,a,fn,p)) abort();
    if (++launched <= 2) while (!blocked) sched_yield();
    return 0;
}
static int waiting(pthread_cond_t *c, pthread_mutex_t *m) {
    blocked = 1;
    return pthread_cond_wait(c,m);
}
static int finish(pthread_t t, void **p) {
    joined++;
    return pthread_join(t,p);
}
#define pthread_create start
#define pthread_cond_wait waiting
#define pthread_join finish
"""

with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "main.arn"
    path.write_text(source)
    body = subprocess.check_output([compiler, "emit-c", path], text=True)
    subprocess.run([compiler, "fmt", path, "--check"], check=True)
    for prefix in (probe, """
#include <pthread.h>
#define pthread_create(...) 1
#define pthread_join(...) (abort(),0)
"""):
        c = path.with_suffix(".c")
        exe = path.with_suffix("")
        c.write_text(prefix + body)
        subprocess.run(["cc", "-std=c17", "-pthread", "-fsanitize=address,undefined", c, "-o", exe], check=True)
        p = subprocess.run([exe], capture_output=True, text=True, check=True, timeout=15)
        assert p.stdout == "1\nAFFIRMATIVE\nNEGATIVE\n" + "AFFIRMATIVE\n" * 3 + "1\n2\n3\n4\nAFFIRMATIVE\n" and not p.stderr, p

    for old, new, line, code in [
        ("XS, 1", "XS, 0", 2, "E010"),
        ("XS, 1", "XS, 1025", 2, "E010"),
        ("XS, 1", "XS, list.length(XS)", 2, "E010"),
        ("XS, 1", "XS, NEGATIVE", 2, "E010"),
        ("XS, 1", "XS", 2, "E021"),
        ("XS, 1", "2, 1", 2, "E010"),
        ("XS, 1", '["x"], 1', 2, "E010"),
        ("STAY HERE Q", "LIQUID METAL Q", 2, "E010"),
        ("task.receive(Q)", "Q", 3, "E010"),
        ("task.receive(Q)", "task.receive(XS)", 3, "E010"),
        ("task.close(Q)", "task.close(XS)", 12, "E010"),
        ("task.close(Q)", "task.close(UNKNOWN)", 12, "E007"),
        ("int?", "int", 3, "E010"),
    ]:
        path.write_text(source.replace(old, new, 1))
        p = subprocess.run([compiler, "check", path], text=True, capture_output=True)
        assert p.returncode == 1 and f"main.arn:{line}:" in p.stderr and code in p.stderr, (new, p)

    # Only a checked item can serve as a method receiver.
    record = """
TRUST ME READER
    DO IT LEARN IT WELL READ() void

WHAT'S IN THIS METER
    VALUE: int

YOU ARE JOHN CONNOR READER for METER
    DO IT LEARN IT WELL READ() void
        TALK TO THE HAND self.VALUE
        TAKE IT BACK

IT'S SHOWTIME
    STAY HERE Q = task.queue([METER(VALUE = 40)], 1)
    Q.READ()
"""
    path.write_text(record)
    p = subprocess.run([compiler, "check", path], text=True, capture_output=True)
    assert p.returncode == 1 and "main.arn:15:5: E010" in p.stderr, p
    path.write_text(record.replace("Q.READ()", """STAY HERE X = task.receive(Q)
    WHAT IF THIS IS A DREAM X != NO CHANCE
        X.READ()"""))
    assert subprocess.check_output([compiler, "run", path]) == b"40\n"

example = Path("examples/tasks/queue.arn")
subprocess.run([compiler, "fmt", example, "--check"], check=True)
assert subprocess.check_output([compiler, "run", example]) == Path("tests/output/queue.txt").read_bytes()
