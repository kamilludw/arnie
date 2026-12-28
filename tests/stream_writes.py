"""Instrument native stream writers at stdio boundaries and at program return."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

program = """\
DO IT LEARN IT WELL SEND(W: int) int
    STAY HERE DATA, ERR = ioRead("input")
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK 99
    STAY HERE N, FIRST = ioWriteSome(W, DATA)
    WHAT IF THIS IS A DREAM FIRST != NO CHANCE
        WHAT IF THIS IS A DREAM FIRST == IoError.Write
            TAKE IT BACK 10
        TAKE IT BACK 99
    STAY HERE LAST = ioWriteChunk(W, bytes.slice(DATA, N, bytes.length(DATA)))
    WHAT IF THIS IS A DREAM LAST != NO CHANCE
        WHAT IF THIS IS A DREAM LAST == IoError.Write
            TAKE IT BACK 11
        TAKE IT BACK 99
    STAY HERE SIZE, ISSUE = ioOffset(W)
    WHAT IF THIS IS A DREAM ISSUE != NO CHANCE
        TAKE IT BACK 99
    WHAT IF THIS IS A DREAM SIZE != bytes.length(DATA)
        TAKE IT BACK 99
    TAKE IT BACK 0

IT'S SHOWTIME
    STAY HERE MODE, BAD = ioArgument(0)
    WHAT IF THIS IS A DREAM BAD != NO CHANCE
        HASTA LA VISTA, BABY 99
    WHAT IF THIS IS A DREAM MODE == "scope"
        STAY HERE CODE, END, ERR = ioWithStream("out", AFFIRMATIVE, SEND)
        WHAT IF THIS IS A DREAM ERR != NO CHANCE
            HASTA LA VISTA, BABY 99
        WHAT IF THIS IS A DREAM END != NO CHANCE
            WHAT IF THIS IS A DREAM END == IoError.Write
                HASTA LA VISTA, BABY CODE + 20
            HASTA LA VISTA, BABY 99
        ioStatus(CODE)
    I GUESS NOT
        STAY HERE W, OPEN = ioWriter("out")
        WHAT IF THIS IS A DREAM OPEN != NO CHANCE
            WHAT IF THIS IS A DREAM OPEN == IoError.Open
                HASTA LA VISTA, BABY 40
            HASTA LA VISTA, BABY 99
        STAY HERE STATUS = SEND(W)
        WHAT IF THIS IS A DREAM MODE == "auto"
            HASTA LA VISTA, BABY STATUS
        STAY HERE CLOSE = ioClose(W)
        WHAT IF THIS IS A DREAM CLOSE != NO CHANCE
            WHAT IF THIS IS A DREAM CLOSE == IoError.Write
                HASTA LA VISTA, BABY STATUS + 20
            HASTA LA VISTA, BABY 99
        ioStatus(STATUS)
"""

prefix = rb"""
#define _POSIX_C_SOURCE 200809L
#define _DARWIN_C_SOURCE 1
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <signal.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define ARNIE_HTTP_THREADS 1
static void caught(int signum) { _Exit(90); }
static void inspect(void) {
    struct sigaction state;
    assert(!sigaction(SIGPIPE,NULL,&state));
    assert(state.sa_handler == caught && state.sa_flags == 0);
    assert(sigismember(&state.sa_mask,SIGUSR1) == 1);
}
static int fault;
static _Atomic int configs;
static int configure(int fd, int op, int value) {
    assert(op == F_SETNOSIGPIPE && value == 1);
    ++configs;
    if (fault == 'f') { errno = EIO; return -1; }
    return fcntl(fd,op,value);
}
static size_t submit(const void *p, size_t size, size_t n, FILE *file) {
    inspect();
    if (fault == 'i') { errno = EINTR; return 0; }
    if (fault == 's' && n > 2) n = 2;
    return fwrite(p,size,n,file);
}
static int finish_file(FILE *file) {
    inspect();
    return fclose(file);
}
#define fwrite submit
#define fclose finish_file
#define fcntl configure
#define main program
"""

suffix = rb"""
#undef main
static _Atomic int ready;
static void *worker(void *arg) {
    String path = {.bytes=arg,.length=strlen(arg)}, data = {.bytes=arg,.length=1};
    IoHandle w = ioWriter(&path);
    assert(!w.r1.present);
    ++ready;
    while (ready < 2) {}
    for (int i=0; i<2048; ++i) {
        assert(!ioWriteChunk(w.r0,&data).present);
        IoHandle step = ioWriteSome(w.r0,&data);
        assert(!step.r1.present && step.r0 == 1);
    }
    assert(!ioClose(w.r0).present);
    return NULL;
}
int main(int argc, char **argv) {
    struct sigaction action = {.sa_handler=caught};
    sigemptyset(&action.sa_mask);
    sigaddset(&action.sa_mask,SIGUSR1);
    assert(!sigaction(SIGPIPE,&action,NULL));
    inspect();
    fault = argv[2][0];
    int status = 0;
    if (fault == 't') {
        pthread_t a, b;
        assert(!pthread_create(&a,NULL,worker,"a"));
        assert(!pthread_create(&b,NULL,worker,"b"));
        assert(!pthread_join(a,NULL) && !pthread_join(b,NULL));
    } else status = program(argc,argv);
    inspect();
    assert(configs == (fault == 't' ? 2 : 1));
    return status;
}
"""

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    source = root / "main.arn"
    exe = root / "run"
    source.write_text(program)
    compiler = Path(sys.argv[1]).resolve()
    subprocess.run([compiler, "fmt", source, "--check"], check=True)
    assert subprocess.check_output([compiler, "fmt", source, "--stdout"]) == program.encode()
    code = subprocess.check_output([compiler, "emit-c", source])
    subprocess.run(["cc", "-std=c17", "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "-x", "c", "-", "-o", exe], input=prefix + code + suffix, check=True)

    def check(mode, data, status, fault="", broken=False):
        (root / "input").write_bytes(data)
        target = root / "out"
        target.unlink(missing_ok=True)
        if broken:
            target.symlink_to("/dev/fd/1")
            r, w = os.pipe()
            os.close(r)
            with os.fdopen(w, "wb") as pipe:
                p = subprocess.run([exe, mode, fault], cwd=root, stdout=pipe,
                                   stderr=subprocess.PIPE, timeout=10)
        else:
            p = subprocess.run([exe, mode, fault], cwd=root, capture_output=True, timeout=10)
            assert not p.stdout, p
        assert p.returncode == status and not p.stderr, p
        if not broken and fault != "t":
            return target.read_bytes()

    for mode in ("explicit", "scope", "auto"):
        for data in (b"", b"a\0b", b"x"*65536 + b"!"):
            assert check(mode, data, 0) == data
        check(mode, b"x", 0 if mode == "auto" else 20, broken=True)
        check(mode, b"x"*65536, 10 if mode == "auto" else 30, broken=True)
    assert check("explicit", b"abcd", 0, "s") == b"abcd"
    assert check("explicit", b"abcde", 31, "s") == b"abcd"
    assert check("explicit", b"abc", 30, "i") == b""
    assert check("explicit", b"abc", 40, "f") == b""
    check("explicit", b"", 0, "t")
    for name in ("a", "b"):
        assert (root / name).read_bytes() == name.encode() * 4096

    # All buffered writer clients use the same descriptor protection.
    source.write_text("""IT'S SHOWTIME
    STAY HERE W, OPEN = ioWriter("out")
    WHAT IF THIS IS A DREAM OPEN == NO CHANCE
        STAY HERE _ = ioCsvWrite(W, ["a"])
        STAY HERE R, START = ioReader("input")
        WHAT IF THIS IS A DREAM START == NO CHANCE
            STAY HERE _, _ = ioCopy(R, W, 4)
        STAY HERE _ = ioClose(W)
""")
    clients = subprocess.check_output([compiler, "emit-c", source])
    assert b"signal(SIGPIPE" not in clients
    for command in sys.argv[2:]:
        code = subprocess.check_output([compiler, command, "examples/stream.arn"])
        assert b"signal(SIGPIPE" not in code
        subprocess.run(["cc", "-std=c17", "-x", "c", "-", "-o", exe], input=code, check=True)
        (root / "input").write_bytes(b"\0x" * 40000)
        subprocess.run([exe, "input", "out"], cwd=root, check=True, timeout=10)
        assert (root / "out").read_bytes() == (root / "input").read_bytes()

    for test, diagnostic in [
        ('STAY HERE _ = ioWriteChunk(1, "x")', b"E010"),
        ('ioWriteChunk(1, bytes.encode("x"))', b"E020"),
        ('STAY HERE _, _ = ioWriteSome(1)', b"E021"),
        ('STAY HERE _ = ioClose(MISSING)', b"E007"),
    ]:
        source.write_text("IT'S SHOWTIME\n    " + test + "\n")
        p = subprocess.run([compiler, "check", source], capture_output=True)
        assert p.returncode == 1 and diagnostic in p.stderr and not p.stdout, p
    source.write_text("""LEARN IT WELL BAD(H: int) IoError?
    TAKE IT BACK ioWriteChunk(H, bytes.encode("x"))

IT'S SHOWTIME
    TALK TO THE HAND 1
""")
    p = subprocess.run([compiler, "check", source], capture_output=True)
    assert p.returncode == 1 and b"E018" in p.stderr and not p.stdout, p

    # Immediate writes retain their guards in both native and public IR output.
    source.write_text("""IT'S SHOWTIME
    STAY HERE ERR = ioStdout(bytes.encode("ok"))
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        WHAT IF THIS IS A DREAM ERR == IoError.Write
            ioStatus(42)
""")
    for command in sys.argv[2:]:
        code = subprocess.check_output([compiler, command, source])
        subprocess.run(["cc", "-std=c17", "-x", "c", "-", "-o", exe], input=code, check=True)
        assert subprocess.check_output([exe], timeout=10) == b"ok"
        r, w = os.pipe()
        os.close(r)
        with os.fdopen(w, "wb") as pipe:
            p = subprocess.run([exe], stdout=pipe, stderr=subprocess.PIPE, timeout=10)
            assert p.returncode == 42 and not p.stderr, (command, p)
