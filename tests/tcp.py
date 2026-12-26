"""Check host signatures, error guards and loopback boundaries."""
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "main.arn"
    for statement, code in [
        ('STAY HERE _, _ = ioTcpListen("0")', 'E010'),
        ('STAY HERE _, _ = ioTcpRead(1, 1)', 'E021'),
        ('STAY HERE H, _ = ioTcpListen(0)', 'E020'),
        ('STAY HERE H, E = ioTcpListen(0)\n    TALK TO THE HAND H', 'E010'),
        ('STAY HERE _, _ = ioTcpWrite(0, "a", 0)', 'E010'),
        ('STAY HERE _, _ = ioTcpListen(0)', 'E018'),
    ]:
        if code == 'E018':
            path.write_text(f"""LEARN IT WELL PURE() int
    {statement}
    TAKE IT BACK 0

IT'S SHOWTIME
    TALK TO THE HAND PURE()
""")
        else:
            path.write_text("IT'S SHOWTIME\n    " + statement + "\n")
        p = subprocess.run([compiler, "check", path], capture_output=True, text=True)
        assert p.returncode == 1 and code in p.stderr, p

    path.write_text("""DO IT LEARN IT WELL ARG(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

DO IT LEARN IT WELL CHECK() int
    STAY HERE H, E = ioTcpListen(0)
    WHAT IF THIS IS A DREAM E != NO CHANCE
        TAKE IT BACK -1
    STAY HERE PORT, P = ioTcpPort(H)
    WHAT IF THIS IS A DREAM P != NO CHANCE
        TAKE IT BACK -2
    STAY HERE C, CONNECT = ioTcpConnect(PORT, 2000)
    WHAT IF THIS IS A DREAM CONNECT != NO CHANCE
        TAKE IT BACK -3
    STAY HERE S, ACCEPT = ioTcpAccept(H, 2000)
    WHAT IF THIS IS A DREAM ACCEPT != NO CHANCE
        TAKE IT BACK -4
    STAY HERE _, T = ioTcpRead(S, ARG(1), ARG(5))
    WHAT IF THIS IS A DREAM T != NO CHANCE
        TALK TO THE HAND T == IoError.Timeout
    STAY HERE EMPTY, ZERO = ioTcpRead(S, 0, 0)
    WHAT IF THIS IS A DREAM ZERO == NO CHANCE
        TALK TO THE HAND bytes.length(EMPTY)
    STAY HERE N, W = ioTcpWrite(C, bytes.encode(""), 0)
    WHAT IF THIS IS A DREAM W == NO CHANCE
        TALK TO THE HAND N
""")
    calls = ["ioTcpListen(-1)", "ioTcpListen(65536)", "ioTcpConnect(0, 1)",
             "ioTcpConnect(PORT, -1)", "ioTcpAccept(S, 1)", "ioTcpRead(H, 1, 1)",
             "ioTcpWrite(H, bytes.encode(\"a\"), 1)", "ioReadSome(C, 1)",
             "ioWriteSome(C, bytes.encode(\"a\"))", "ioOffset(S)", "ioTcpRead(C, -1, 1)"]
    with path.open("a") as out:
        for i, call in enumerate(calls):
            out.write(f"""    STAY HERE _, BAD{i} = {call}
    WHAT IF THIS IS A DREAM BAD{i} != NO CHANCE
        TALK TO THE HAND BAD{i} == IoError.Argument
""")
        out.write("""    TAKE IT BACK H

IT'S SHOWTIME
    STAY HERE STALE = CHECK()
    STAY HERE ISSUE = ioClose(STALE)
    WHAT IF THIS IS A DREAM ISSUE != NO CHANCE
        TALK TO THE HAND ISSUE == IoError.Argument
""")
    p = subprocess.run([compiler, "run", path], capture_output=True, text=True, timeout=15)
    expected = '1\n5\nAFFIRMATIVE\n0\n0\n' + 'AFFIRMATIVE\n' * (len(calls) + 1)
    assert p.returncode == 0 and p.stdout == expected and not p.stderr, p

    # No unused timeout constant in generated drivers built with -Werror.
    path.write_text("IT'S SHOWTIME\n    ioStatus(0)\n")
    source = subprocess.check_output([compiler, "emit-c", path], text=True)
    assert "static const OptIoError ioTimeoutError" not in source

    # Only programs using TCP gain an extra match arm.
    legacy = """IT'S SHOWTIME
    # ioTcpListen(0)
    TALK TO THE HAND "STAY HERE S, E = ioTcpListen(0)"
    STAY HERE _, E = ioArgument(-1)
    WHAT IF THIS IS A DREAM E != NO CHANCE
        HOW DO I LOOK E
            Argument
                TALK TO THE HAND 1
            Encoding
                TALK TO THE HAND 2
            Path
                TALK TO THE HAND 3
            Open
                TALK TO THE HAND 4
            Read
                TALK TO THE HAND 5
            Write
                TALK TO THE HAND 6
"""
    path.write_text(legacy)
    subprocess.run([compiler, "check", path], check=True)
    quoted = legacy.replace("ioTcpListen(0)", "ioHttpRead(1, 2)")
    path.write_text(quoted)
    subprocess.run([compiler, "check", path], check=True)
    path.write_text(quoted.replace("    # ", "    STAY HERE _, _ = ") +
                    "            Timeout\n                TALK TO THE HAND 7\n")
    subprocess.run([compiler, "check", path], check=True)
    # A legacy function with a new host spelling still owns its name.
    shadow = """LEARN IT WELL ioHttpRead(n: int) int
    TAKE IT BACK n

""" + legacy.replace("    # ioTcpListen(0)", "    STAY HERE result = ioHttpRead(1)\n    TALK TO THE HAND result")
    shadow = shadow.replace("_, E =", "_, e =").replace("DREAM E ", "DREAM e ").replace("LOOK E", "LOOK e")
    path.write_text(shadow)
    subprocess.run([compiler, "--legacy-names", "check", path], check=True)
    for name in ("ioHttpServe", "ioHttpServeParallel", "ioHttpStop", "ioHttpCancelled", "ioRunTimed"):
        path.write_text(shadow.replace("ioHttpRead", name))
        subprocess.run([compiler, "--legacy-names", "check", path], check=True)
        path.write_text(legacy.replace("ioTcpListen", name))
        subprocess.run([compiler, "check", path], check=True)
    path.write_text(legacy.replace("ioTcpListen", "ioHttpCancelled").replace("    # ", "    STAY HERE _, _ = "))
    p = subprocess.run([compiler, "check", path], capture_output=True, text=True)
    assert p.returncode == 1 and "E024" in p.stderr, p
    path.write_text(path.read_text() + "            Timeout\n                TALK TO THE HAND 7\n")
    subprocess.run([compiler, "check", path], check=True)
    network = legacy.replace('    # ', '    STAY HERE _, _ = ')
    path.write_text(network)
    p = subprocess.run([compiler, "check", path], capture_output=True, text=True)
    assert p.returncode == 1 and "E024" in p.stderr, p
    path.write_text(network + "            Timeout\n                TALK TO THE HAND 7\n")
    subprocess.run([compiler, "check", path], check=True)

    example = Path('examples/network/echo.arn')
    subprocess.run([compiler, 'fmt', example, '--check'], check=True)
    result = subprocess.run([compiler, 'run', example], capture_output=True, timeout=15, check=True)
    assert result.stdout == Path('tests/output/echo.txt').read_bytes() and not result.stderr
    path.write_text(example.read_text() + """    STAY HERE _, _ = ioCsvRead(0)
    STAY HERE ISSUE = ioGzip(0, 0, 0, 0)
    TALK TO THE HAND ISSUE == NO CHANCE
""")
    source = subprocess.check_output([compiler, "emit-c", path], text=True)
    (path.parent / 'main.c').write_text(source)
    probe = path.with_suffix(".cprobe")
    probe.write_text(r"""#define _POSIX_C_SOURCE 200809L
#include <assert.h>
#include <unistd.h>
static int closes;
static int counted(int fd) {
    ++closes;
    return close(fd);
}
#define close counted
#define main program
#include "main.c"
#undef main
static void expect(OptIoError got, OptIoError want) {
    assert(got.present && got.value.tag == want.value.tag);
}
int main(void) {
    alarm(10);
    IoHandle server = ioTcpListen(0), port = ioTcpPort(server.r0);
    assert(!server.r1.present && !port.r1.present);
    expect(ioTcpListen(port.r0).r1,ioOpenError);
    assert(closes == 1);
    IoHandle c = ioTcpConnect(port.r0,2000), s = ioTcpAccept(server.r0,2000);
    assert(!c.r1.present && !s.r1.present);
    expect(ioCsvRead(c.r0).r1,ioArgumentError);
    expect(ioCsvIssue(c.r0).r1,ioArgumentError);
    expect(ioCsvWrite(c.r0,(List){0}),ioArgumentError);
    expect(ioGzip(c.r0,s.r0,1,1),ioArgumentError);
    int fd = tcpFd(c.r0,0);
    assert(fcntl(fd,F_GETFD) & FD_CLOEXEC);
    struct linger reset = {1,0};
    assert(!setsockopt(fd,SOL_SOCKET,SO_LINGER,&reset,sizeof reset));
    assert(!ioClose(c.r0).present);
    expect(ioTcpRead(s.r0,1,2000).r1,ioReadError);
    String data = {.bytes="x",.length=1};
    expect(ioTcpWrite(s.r0,&data,2000).r1,ioWriteError);
    ioCleanup(0);
    assert(!streams && closes == 4);
}
""")
    exe = path.parent / 'probe'
    subprocess.run(['cc', '-x', 'c', '-std=c17', '-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all', probe, '-lz', '-o', exe], check=True)
    subprocess.run([exe], check=True, timeout=15)
