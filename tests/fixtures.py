"""Replay one library against disk and test-only paths."""
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()


def run(mode, text, status=0):
    source.write_text(text)
    p = subprocess.run([compiler, mode, source], cwd=root, capture_output=True,
                       text=True, timeout=30)
    assert p.returncode == status, p
    if not status:
        assert not p.stderr, p
    return p


common = """DO IT LEARN IT WELL VISIT(PATH: string, KIND: string) int
    TALK TO THE HAND PATH
    TALK TO THE HAND KIND
    TAKE IT BACK 0

DO IT LEARN IT WELL LABEL(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

COME OVER AND FIND OUT "read"
    SETUP
    STAY HERE N, ERR = ioWalk("tree", 2, 4, VISIT)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        NO FEAR N == 3
    I GUESS NOT
        NO FEAR NEGATIVE
    STAY HERE R, OPEN = ioReader("tree/a/b")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE A, OK, E = ioReadExact(R, 3)
        WHAT IF THIS IS A DREAM E == NO CHANCE
            NO FEAR OK && A == bytes.encode("abc")
        I GUESS NOT
            NO FEAR NEGATIVE
        STAY HERE B, MORE, END = ioReadExact(R, 1)
        WHAT IF THIS IS A DREAM END == NO CHANCE
            NO FEAR !MORE && B == bytes.encode("")
        I GUESS NOT
            NO FEAR NEGATIVE
        NO FEAR ioClose(R) == NO CHANCE
    I GUESS NOT
        NO FEAR NEGATIVE
"""

setup = """NO FEAR ioFixture("tree/z", bytes.encode(""), 0, -1, NEGATIVE) == NO CHANCE
    NO FEAR ioFixture("tree/a/b", bytes.encode("abc"), 1, -1, NEGATIVE) == NO CHANCE"""

faults = """
COME OVER AND FIND OUT "faults"
    STAY HERE ISSUE_1 = ioFixture("../host", bytes.encode(""), 0, -1, NEGATIVE)
    WHAT IF THIS IS A DREAM ISSUE_1 != NO CHANCE
        NO FEAR ISSUE_1 == IoError.Path
    I GUESS NOT
        NO FEAR NEGATIVE
    STAY HERE _, HOST = ioRead("host")
    WHAT IF THIS IS A DREAM HOST != NO CHANCE
        NO FEAR HOST == IoError.Open
    I GUESS NOT
        NO FEAR NEGATIVE
    STAY HERE ISSUE_3 = ioWrite("host", bytes.encode("lost"))
    WHAT IF THIS IS A DREAM ISSUE_3 != NO CHANCE
        NO FEAR ISSUE_3 == IoError.Open
    I GUESS NOT
        NO FEAR NEGATIVE
    STAY HERE _, MISSING = ioWalk("tree", 1, 1, VISIT)
    WHAT IF THIS IS A DREAM MISSING != NO CHANCE
        NO FEAR MISSING == IoError.Open
    I GUESS NOT
        NO FEAR NEGATIVE
    NO FEAR ioFixture("a", bytes.encode("abc"), LABEL(1), LABEL(2), NEGATIVE) == NO CHANCE
    STAY HERE ISSUE_5 = ioFixture("a/b", bytes.encode(""), 0, -1, NEGATIVE)
    WHAT IF THIS IS A DREAM ISSUE_5 != NO CHANCE
        NO FEAR ISSUE_5 == IoError.Path
    I GUESS NOT
        NO FEAR NEGATIVE
    STAY HERE ISSUE_6 = ioFixture("b", bytes.encode(""), -1, -1, NEGATIVE)
    WHAT IF THIS IS A DREAM ISSUE_6 != NO CHANCE
        NO FEAR ISSUE_6 == IoError.Argument
    I GUESS NOT
        NO FEAR NEGATIVE
    NO FEAR ioFixture("b", bytes.encode(""), 0, -1, AFFIRMATIVE) == NO CHANCE
    STAY HERE R, OPEN = ioReader("a")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE A, E = ioReadSome(R, 8)
        WHAT IF THIS IS A DREAM E == NO CHANCE
            NO FEAR A == bytes.encode("a")
        I GUESS NOT
            NO FEAR NEGATIVE
        STAY HERE _, _, BAD = ioReadExact(R, 2)
        WHAT IF THIS IS A DREAM BAD != NO CHANCE
            NO FEAR BAD == IoError.Read
        I GUESS NOT
            NO FEAR NEGATIVE
        STAY HERE POS, ISSUE = ioOffset(R)
        WHAT IF THIS IS A DREAM ISSUE == NO CHANCE
            NO FEAR POS == 2
        I GUESS NOT
            NO FEAR NEGATIVE
        STAY HERE ISSUE_8 = ioClose(R)
        WHAT IF THIS IS A DREAM ISSUE_8 != NO CHANCE
            NO FEAR ISSUE_8 == IoError.Read
        I GUESS NOT
            NO FEAR NEGATIVE
    I GUESS NOT
        NO FEAR NEGATIVE
    STAY HERE H, ERR = ioReader("b")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        STAY HERE ISSUE_9 = ioClose(H)
        WHAT IF THIS IS A DREAM ISSUE_9 != NO CHANCE
            NO FEAR ISSUE_9 == IoError.Read
        I GUESS NOT
            NO FEAR NEGATIVE
        STAY HERE ISSUE_10 = ioClose(H)
        WHAT IF THIS IS A DREAM ISSUE_10 != NO CHANCE
            NO FEAR ISSUE_10 == IoError.Argument
        I GUESS NOT
            NO FEAR NEGATIVE
    I GUESS NOT
        NO FEAR NEGATIVE
"""

boundary = """COME OVER AND FIND OUT "boundary"
    STAY HERE H, OPEN = ioReader("host")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        NO FEAR ioFixture("aa", bytes.encode("1"), 0, -1, NEGATIVE) == NO CHANCE
        NO FEAR ioFixture("a/f", bytes.encode("2"), 0, -1, NEGATIVE) == NO CHANCE
        STAY HERE DATA, ERR = ioReadSome(H, 8)
        WHAT IF THIS IS A DREAM ERR == NO CHANCE
            NO FEAR DATA == bytes.encode("safe")
        I GUESS NOT
            NO FEAR NEGATIVE
        NO FEAR ioClose(H) == NO CHANCE
    I GUESS NOT
        NO FEAR NEGATIVE
    STAY HERE STATUS, OUTPUT, CUT, ISSUE = ioRun(["/bin/cat", "host"], [], 8)
    WHAT IF THIS IS A DREAM ISSUE == NO CHANCE
        NO FEAR STATUS == 0 && !CUT && OUTPUT == bytes.encode("safe")
    I GUESS NOT
        NO FEAR NEGATIVE
    STAY HERE NAMES, DIR = ioDirectory(".")
    WHAT IF THIS IS A DREAM DIR == NO CHANCE
        REPEAT NAME in NAMES
            TALK TO THE HAND NAME
    I GUESS NOT
        NO FEAR NEGATIVE
    STAY HERE PATHS, GLOB = ioGlob(".", "a/*", 2, 8)
    WHAT IF THIS IS A DREAM GLOB == NO CHANCE
        REPEAT PATH in PATHS
            TALK TO THE HAND PATH
    I GUESS NOT
        NO FEAR NEGATIVE
"""

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    source = root / "case.arn"
    (root / "host").write_text("safe")
    (root / "tree/a").mkdir(parents=True)
    (root / "tree/a/b").write_bytes(b"abc")
    (root / "tree/z").touch()
    disk = run("test", common.replace("    SETUP\n", "")).stdout
    memory = common.replace("SETUP", setup)
    assert run("test", memory).stdout == disk
    run("fmt", memory + faults)
    assert source.read_text() == memory + faults
    for _ in range(3):
        out = run("test", memory + faults).stdout
        assert "1\n2\n" in out and "2 passed, 0 failed" in out, out
        assert (root / "host").read_text() == "safe"
    assert run("test", boundary).stdout == "PASS boundary\na\naa\na/f\n1 passed, 0 failed\n"
    assert "E010" in run("check", memory.replace("0, -1", "NEGATIVE, -1"), 1).stderr
    assert "test block" in run("check", "IT'S SHOWTIME\n    STAY HERE E = " +
                               'ioFixture("a", bytes.encode(""), 0, -1, NEGATIVE)\n', 1).stderr

    if "--measure" in sys.argv:
        # Time construction only. Keep paths, validation and cleanup outside the timer.
        c = root / "probe.c"
        probe = run("emit-c", memory + "\nIT'S SHOWTIME\n    TALK TO THE HAND 0\n")
        c.write_text("#define main program\n" + probe.stdout + r"""
#undef main
#include <time.h>
#include <assert.h>
#include <unistd.h>
static double now(void) {
    struct timespec t;
    assert(!clock_gettime(CLOCK_MONOTONIC,&t));
    return t.tv_sec + t.tv_nsec * 1e-9;
}
int main(int argc, char **argv) {
    String *paths[256];
    Part p = text_part("abc");
    String *data = build_string(&p,1,0,0,0,0);
    for (int i=0;i<256;i++) {
        char buf[32];
        snprintf(buf,sizeof buf,"file%d",i);
        Part name = text_part(buf);
        paths[i] = build_string(&name,1,0,0,0,0);
    }
    double start = now();
    for (int i=0;i<256;i++) {
        OptIoError e = argc>1 ? ioFixture(paths[i],data,0,-1,0) : ioWrite(paths[i],data);
        assert(!e.present);
    }
    printf("%.6f\n",(now()-start)*1000);
    for (int i=0;i<256;i++) {
        IoResult r = ioRead(paths[i]);
        assert(!r.r1.present && r.r0->length==3 && !memcmp(r.r0->bytes,"abc",3));
        arc(r.r0,0);
        if (argc==1) assert(!unlink(paths[i]->bytes));
        else assert(access(paths[i]->bytes,F_OK));
        arc(paths[i],0);
    }
    fixtureClear();
    arc(data,0);
}
""")
        exe = root / "probe"
        subprocess.run(["cc", "-std=c17", "-O2", c, "-o", exe], check=True)
        samples = {"disk": [], "memory": []}
        for i in range(10):
            for mode in (list(samples) if i % 2 else list(reversed(samples))):
                command = [exe] if mode == "disk" else [exe, mode]
                samples[mode].append(float(subprocess.check_output(command, cwd=root)))
        for mode, times in samples.items():
            print(mode, statistics.median(times[1:]), "ms", times[1:])
