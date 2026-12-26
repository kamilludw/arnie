"""Native child stdin, duplex pressure, deadlines and descriptor ownership."""
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()


def invoke(command, *args, error=None):
    result = subprocess.run([compiler, command, "main.arn", *args], cwd=root,
                            capture_output=True, text=True, timeout=15)
    if error:
        assert result.returncode == 1 and error in result.stderr and not result.stdout, result
    else:
        assert not result.returncode and not result.stderr, result
    return result.stdout


with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    source = root / "main.arn"
    for statement, code in [
        ('STAY HERE _, _, _, _ = ioRunInput([], [], "", 0)', 'E010'),
        ('STAY HERE _, _, _, _ = ioRunTimedInput([], [], bytes.encode(""), 0)', 'E021'),
        ('STAY HERE N, _, _, _ = ioRunInput([], [], bytes.encode(""), 0)', 'E020'),
        ('STAY HERE _, B, _, E = ioRunTimedInput([], [], bytes.encode(""), 1, 2)\n'
         '    TALK TO THE HAND bytes.length(B)', 'E010'),
    ]:
        source.write_text("IT'S SHOWTIME\n    " + statement + "\n")
        invoke("emit-c", error=code)
    for call in ('ioRunInput([], [], bytes.encode(""), 0)',
                 'ioRunTimedInput([], [], bytes.encode(""), 0, 0)'):
        source.write_text(f"""LEARN IT WELL PURE() int
    STAY HERE _, _, _, _ = {call}
    TAKE IT BACK 1

IT'S SHOWTIME
    TALK TO THE HAND PURE()
""")
        invoke("check", error="E018")

    (root / "data").write_bytes(bytes(range(256)) * 4096)
    child = r"""
#include <unistd.h>
#include <string.h>
int main(int argc, char **argv) {
    if (argc != 2) return 1;
    if (!strcmp(argv[1],"stall")) {
        close(1);
        close(2);
        sleep(8);
        return 2;
    }
    if (!strcmp(argv[1],"early")) {
        close(0);
        return write(1,"ok",2)==2 ? 37 : 3;
    }
    unsigned char b[4096] = {255,0};
    for (int i=0; i<256; ++i)
        if (write(1+i%2,b,sizeof b)!=sizeof b) return 4;
    int count = 0;
    ssize_t n;
    while ((n=read(0,b,sizeof b))>0)
        for (ssize_t i=0; i<n; ++i)
            if (b[i]!=(unsigned char)count++) return 5;
    return n || count!=1048576 ? 6 : 42;
}
"""
    subprocess.run(["cc", "-std=c17", "-x", "c", "-", "-o", "child"],
                   cwd=root, input=child, text=True, check=True)
    program = """DO IT LEARN IT WELL MARK(A: string) string
    TALK TO THE HAND A
    TAKE IT BACK A

DO IT LEARN IT WELL INPUT(B: bytes) bytes
    TALK TO THE HAND bytes.length(B)
    TAKE IT BACK B

DO IT LEARN IT WELL NUMBER(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

IT'S SHOWTIME
    STAY HERE DATA, ERR = ioRead("data")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        STAY HERE N, B, CUT, E = ioRunTimedInput([MARK("./child"), "both"], [MARK("A=")], INPUT(DATA), NUMBER(65536), NUMBER(5000))
        WHAT IF THIS IS A DREAM E == NO CHANCE
            TALK TO THE HAND N
            TALK TO THE HAND CUT
            TALK TO THE HAND bytes.length(B)
            TALK TO THE HAND bytes.at(B, 0)
            TALK TO THE HAND bytes.at(B, 1)
        STAY HERE S, OUT, MORE, F = ioRunInput(["./child", "early"], [], DATA, 2)
        WHAT IF THIS IS A DREAM F == NO CHANCE
            TALK TO THE HAND S
            TALK TO THE HAND MORE
            TALK TO THE HAND ioStdout(OUT) == NO CHANCE
        STAY HERE R, _, TRUNC, G = ioRunInput(["/bin/cat"], [], DATA, 0)
        WHAT IF THIS IS A DREAM G == NO CHANCE
            TALK TO THE HAND R
            TALK TO THE HAND TRUNC
        STAY HERE Z, _, EXTRA, H = ioRunTimedInput(["/bin/cat"], [], bytes.encode(""), 0, 5000)
        WHAT IF THIS IS A DREAM H == NO CHANCE
            TALK TO THE HAND Z
            TALK TO THE HAND EXTRA
"""
    failures = [
        ('ioRunInput(["./missing"], [], DATA, 1)', 'Open'),
        ('ioRunInput(["/bin/cat"], [], bytes.concat(DATA, bytes.fromInt(0)), 1)', 'Argument'),
        ('ioRunTimedInput(["./missing"], [], DATA, 0, 0)', 'Timeout'),
        ('ioRunTimedInput([""], [], DATA, 0, 0)', 'Path'),
        ('ioRunTimedInput(["./child"], [], DATA, 0, -1)', 'Argument'),
        ('ioRunTimedInput(["./child", "stall"], [], DATA, 0, 100)', 'Timeout'),
    ]
    for i, (call, error) in enumerate(failures):
        program += f"""        STAY HERE _, _, _, ERR{i} = {call}
        WHAT IF THIS IS A DREAM ERR{i} != NO CHANCE
            TALK TO THE HAND ERR{i} == IoError.{error}
"""
    source.write_text(program)
    assert invoke("fmt", "--stdout") == program
    probe = "#define main program\n" + invoke("emit-c") + r"""
#undef main
static int descriptors(void) {
    int count = 0;
    for (int fd=0; fd<1024; fd++) count += fcntl(fd,F_GETFD)>=0;
    return count;
}
int main(int argc, char **argv) {
    int before = descriptors();
    if (program(argc,argv)) return 1;
    return waitpid(-1,NULL,WNOHANG)!=-1 || errno!=ECHILD || descriptors()!=before;
}
"""
    subprocess.run(["cc", "-std=c17", "-O2", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", "-x", "c", "-", "-o", "probe"],
                   input=probe, cwd=root, text=True, check=True)
    lines = subprocess.check_output(["./probe"], cwd=root, timeout=7, text=True).splitlines()
    assert lines == ["./child", "A=", "1048576", "65536", "5000", "42", "AFFIRMATIVE",
                     "65536", "255", "0", "37", "NEGATIVE", "okAFFIRMATIVE", "0",
                     "AFFIRMATIVE", "0", "NEGATIVE"] + ["AFFIRMATIVE"] * len(failures), lines
