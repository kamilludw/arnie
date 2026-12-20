"""Native timed capture, cancellation costs and resource checks."""
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile


def invoke(*args, error=None):
    p = subprocess.run([sys.argv[1], *args], text=True, capture_output=True, timeout=15)
    if error:
        assert p.returncode == 1 and error in p.stderr and not p.stdout, p
    else:
        assert not p.returncode and not p.stderr, p
    return p.stdout


with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    path = root / "main.arn"
    for statement, code in [
        ('STAY HERE _, _, _, _ = ioRunTimed([], [], 0, "x")', 'E010'),
        ('STAY HERE _, _, _, _ = ioRunTimed([], [], 0)', 'E021'),
        ('STAY HERE N, _, _, _ = ioRunTimed([], [], 0, 1)', 'E020'),
        ('STAY HERE N, _, _, E = ioRunTimed([], [], 0, 1)\n    TALK TO THE HAND N', 'E010'),
    ]:
        path.write_text("IT'S SHOWTIME\n    " + statement + "\n")
        invoke("emit-c", path, error=code)
    path.write_text("""LEARN IT WELL PURE() int
    STAY HERE _, _, _, _ = ioRunTimed([], [], 0, 0)
    TAKE IT BACK 1

IT'S SHOWTIME
    TALK TO THE HAND PURE()
""")
    invoke("check", path, error="E018")
    (root / "child.c").write_text("""
#include <string.h>
#include <unistd.h>
int main(int argc, char **argv) {
    if (argc != 2) return 42;
    if (!strcmp(argv[1],"closed")) {
        close(1);
        close(2);
        sleep(8);
        return 1;
    }
    if (!strcmp(argv[1],"descendant")) {
        if (!fork()) sleep(1);
        return 0;
    }
    if (strcmp(argv[1],"$(touch sentinel)")) return 2;
    char block[4096] = {0};
    if (write(1,"a",1)!=1 || write(2,"b",1)!=1) return 3;
    for (int i=0; i<256; i++)
        for (int fd=1; fd<=2; fd++)
            if (write(fd,block,sizeof block)!=sizeof block) return 4;
    return 124;
}
""")
    subprocess.run(["cc", "-std=c17", "child.c", "-o", "child"], cwd=root, check=True)
    program = """DO IT LEARN IT WELL MARK(A: string) string
    TALK TO THE HAND A
    TAKE IT BACK A

DO IT LEARN IT WELL NUMBER(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

IT'S SHOWTIME
    STAY HERE _, _ = ioTcpListen(-1)
    TALK TO THE HAND time.monotonic() != NO CHANCE
    STAY HERE N, B, CUT, E = ioRunTimed([MARK("./child"), "$(touch sentinel)"], [MARK("A=")], NUMBER(2), NUMBER(2147483647))
    WHAT IF THIS IS A DREAM E == NO CHANCE
        TALK TO THE HAND N
        TALK TO THE HAND CUT
        TALK TO THE HAND ioStdout(B) == NO CHANCE
"""
    failures = [
        ('["/bin/sleep", "1"], [], 0, -1', 'Argument'),
        ('["./child"], [], 0, 2147483648', 'Argument'),
        ('["./child"], [], 65537, 1', 'Argument'),
        ('["./missing"], [], 0, 0', 'Timeout'),
        ('["./missing"], [], 0, 5000', 'Open'),
        ('["./child", "descendant"], [], 65536, 40', 'Timeout'),
        ('["/usr/bin/yes"], [], 0, 40', 'Timeout'),
    ]
    for i, (args, kind) in enumerate(failures):
        program += f"""    STAY HERE _, _, _, ERR{i} = ioRunTimed({args})
    WHAT IF THIS IS A DREAM ERR{i} != NO CHANCE
        TALK TO THE HAND ERR{i} == IoError.{kind}
"""
    path.write_text(program)
    assert invoke("fmt", path, "--stdout") == program
    assert subprocess.check_output([Path(sys.argv[1]).resolve(), "run", path], cwd=root,
                                   timeout=10, text=True).splitlines() == [
        "AFFIRMATIVE", "./child", "A=", "2", "2147483647", "124", "AFFIRMATIVE",
        "abAFFIRMATIVE"] + ["AFFIRMATIVE"] * len(failures)
    assert not (root / "sentinel").exists()
    path.write_text("""IT'S SHOWTIME
    STAY HERE _, _, _, ERR = ioRunTimed(["./child", "closed"], [], 0, 10)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TALK TO THE HAND ERR == IoError.Timeout
""")
    probe = "#define main program\n" + invoke("emit-c", path) + r"""
#undef main
static int descriptors(void) {
    int count = 0;
    for (int fd=0; fd<1024; fd++) count += fcntl(fd,F_GETFD)>=0;
    return count;
}
int main(int argc, char **argv) {
    int before = descriptors();
    for (int i=0; i<20; i++) {
        struct timespec a,b;
        if (clock_gettime(CLOCK_MONOTONIC,&a) || program(argc,argv) ||
            clock_gettime(CLOCK_MONOTONIC,&b)) return 1;
        if (waitpid(-1,NULL,WNOHANG)!=-1 || errno!=ECHILD || descriptors()!=before) return 2;
        printf("%d %.3f\n",before,1000.0*(b.tv_sec-a.tv_sec)+(b.tv_nsec-a.tv_nsec)/1e6);
    }
}
"""
    subprocess.run(["cc", "-std=c17", "-O2", "-x", "c", "-", "-o", root / "probe"],
                   input=probe, text=True, check=True)
    lines = subprocess.check_output(["./probe"], cwd=root, timeout=5, text=True).splitlines()
    assert lines[::2] == ["AFFIRMATIVE"] * 20, lines
    samples = [float(line.split()[1]) for line in lines[1::2]]
    assert min(samples) >= 8, samples
    print("descriptors", lines[1].split()[0], "children 0, median/max ms",
          statistics.median(samples), max(samples))

example = "examples/processes/deadline.arn"
invoke("fmt", example, "--check")
assert invoke("run", example) == Path("tests/output/deadline.txt").read_text()
