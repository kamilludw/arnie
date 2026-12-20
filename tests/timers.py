"""Exercise task.wait on a controlled monotonic clock and measure a real wait."""
from pathlib import Path
import resource
import subprocess
import sys
import tempfile
import time

compiler = Path(sys.argv[1]).resolve()


def run(*args):
    p = subprocess.run(args, capture_output=True, text=True, timeout=30)
    assert not p.returncode and not p.stderr, p
    return p.stdout


with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "main.arn"
    entry = "IT'S SHOWTIME\n"
    root = "    STAY HERE H = task.deadline(9223372036854775807)\n"
    path.write_text("""DO IT LEARN IT WELL MARK(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

IT'S SHOWTIME
    STAY HERE H = task.deadline(MARK(9223372036854775807))
    STAY HERE DONE = task.wait(H, MARK(0))
    WHAT IF THIS IS A DREAM DONE != NO CHANCE
        TALK TO THE HAND DONE
    STAY HERE C = task.child(H, 9223372036854775807)
    YOU'RE FIRED H
    STAY HERE STOPPED = task.wait(C, MARK(1))
    WHAT IF THIS IS A DREAM STOPPED != NO CHANCE
        TALK TO THE HAND STOPPED
    TALK TO THE HAND task.wait(C, -1) == NO CHANCE
""")
    expected = "9223372036854775807\n0\nAFFIRMATIVE\n1\nNEGATIVE\nAFFIRMATIVE\n"
    assert run(compiler, "run", path) == expected
    run(compiler, "fmt", path, "--check")
    assert run(compiler, "run", path) == expected
    for expr, code in [
        ("task.wait(H, NEGATIVE) == NO CHANCE", "E010"),
        ("task.wait(H, 0) + 1", "E010"),
        ("task.wait(H, 0", "E005"),
        ("task.wait(H) == NO CHANCE", "E003"),
        ("task.wait(X, 1) == NO CHANCE", "E007"),
        ("task.wait(N, 1) == NO CHANCE", "E010"),
    ]:
        path.write_text(entry + root + "    STAY HERE N = 3\n    TALK TO THE HAND " + expr + "\n")
        p = subprocess.run([compiler, "check", path], text=True, capture_output=True)
        assert p.returncode == 1 and code in p.stderr, p
    path.write_text("LEARN IT WELL WAIT() bool?\n" + root +
                    "    TAKE IT BACK task.wait(H, 1)\n\n" + entry +
                    "    TALK TO THE HAND WAIT() == NO CHANCE\n")
    p = subprocess.run([compiler, "check", path], text=True, capture_output=True)
    assert p.returncode == 1 and "E018" in p.stderr, p

    path.write_text(entry + root + "    TALK TO THE HAND task . wait(H, 250) == NO CHANCE\n")
    generated = run(compiler, "emit-c", path)
    c = path.with_suffix(".c")
    exe = path.with_suffix("")
    # Replace only the timer's host functions and drive the emitted runtime.
    before, timer = generated.split("static OptBool taskWait(", 1)
    fake = """
#include <assert.h>
#include <errno.h>
static int64_t tick;
static int reads, sleeps, active, fault;
static OptInt now(void) {
    ++reads;
    return (OptInt){fault != 1,tick};
}
static int pauseFor(const struct timespec *span, struct timespec *unused) {
    ++active;
    ++sleeps;
    int64_t ms = span->tv_sec*1000 + span->tv_nsec/1000000;
    assert(ms > 0);
    if (fault == 2) { --active; errno=EINVAL; return -1; }
    if (fault == 3) { --active; fault=0; tick++; errno=EINTR; return -1; }
    if (fault == 4) tick += ms+1;
    else tick += ms > 1 ? ms-1 : ms;
    --active;
    return 0;
}
"""
    harness = """
int main(void) {
    for (int i=0;i<10000;++i) {
        OptBool b=taskWait(INT64_MIN,1);
        assert(b.present && !b.value);
    }
    assert(!reads && !sleeps && !active);
    assert(!taskWait(INT64_MAX,-1).present);
    tick=10;
    OptBool b=taskWait(15,5);
    assert(b.present && !b.value && tick==15 && sleeps==2);
    b=taskWait(20,4);
    assert(b.present && b.value && tick==19);
    b=taskWait(19,0);
    assert(b.present && !b.value && tick==19);
    fault=3;
    b=taskWait(22,9);
    assert(b.present && !b.value && tick==22);
    fault=4;
    b=taskWait(25,2);
    assert(b.present && !b.value && tick==25);
    fault=0;
    for (int i=0;i<10000;++i) {
        b=taskWait(tick+1,2);
        assert(b.present && !b.value && !active);
    }
    assert(tick==10025);
    fault=2;
    assert(!taskWait(11000,1).present);
    fault=1;
    assert(!taskWait(11000,1).present);
    fault=0;
    tick=INT64_MAX-1;
    assert(!taskWait(INT64_MAX,2).present);
    assert(!active);
}
"""
    c.write_text("#define main arnieProgram\n" + before + fake + "static OptBool taskWait(" +
                 timer.replace("monotonic_ms()", "now()").replace("nanosleep(", "pauseFor(") +
                 "\n#undef main\n" + harness)
    run("cc", "-std=c17", "-fsanitize=address,undefined", c, "-o", exe)
    run(exe)
    if "--measure" in sys.argv:
        c.write_text(generated)
        run("cc", "-O2", "-std=c17", c, "-o", exe)
        def cpu():
            r = resource.getrusage(resource.RUSAGE_CHILDREN)
            return r.ru_utime + r.ru_stime
        start, used = time.monotonic(), cpu()
        assert run(exe) == "NEGATIVE\n"
        print(f"10000 pre-cancellations and 10000 cutoff wakes, 0 outstanding waits. Elapsed {time.monotonic()-start:.6f}s, CPU {cpu()-used:.6f}s")

    example = Path("examples/tasks/wait.arn")
    run(compiler, "fmt", example, "--check")
    assert run(compiler, "run", example) == Path("tests/output/wait.txt").read_text()
