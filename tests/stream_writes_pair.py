"""Compare uninstrumented release executables and separately count signal/configuration calls."""
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import run, slow, stats

if len(sys.argv) != 3:
    sys.exit("usage: stream_writes_pair.py BASELINE CANDIDATE")

prefix = rb"""
#define _POSIX_C_SOURCE 200809L
#define _DARWIN_C_SOURCE 1
#include <signal.h>
#include <libproc.h>
#include <unistd.h>
#include <stdlib.h>
static int syscalls(void) {
    struct proc_taskinfo info;
    if (proc_pidinfo(getpid(),PROC_PIDTASKINFO,0,&info,sizeof info) != sizeof info) abort();
    return info.pti_syscalls_unix;
}
#include <fcntl.h>
static int signals, configs;
#define signal(s,h) (signals += (s) == SIGPIPE, signal(s,h))
#define fcntl(fd,op,v) (configs += (op) == F_SETNOSIGPIPE, fcntl(fd,op,v))
#define main program
"""
suffix = rb"""
#undef main
int main(int argc,char **argv) {
    int start = syscalls();
    int status = program(argc,argv);
    int delta = syscalls() - start;
    printf("%d %d %d\n",signals,configs,delta);
    return status;
}
"""

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    source = root / "main.arn"
    data, output = root / "input", root / "output"
    expected = b"a\0b!" * 65536
    for call, size in (("ioWriteChunk", 4), ("ioWriteSome", 4), ("ioWriteChunk", 65536)):
        count = len(expected) // size
        data.write_bytes(expected[:size])
        operation = """STAY HERE N, ERROR = ioWriteSome(W, DATA)
        WHAT IF THIS IS A DREAM ERROR != NO CHANCE
            HASTA LA VISTA, BABY 3
        WHAT IF THIS IS A DREAM N != bytes.length(DATA)""" if call == "ioWriteSome" else (
            "WHAT IF THIS IS A DREAM ioWriteChunk(W, DATA) != NO CHANCE")
        source.write_text(f"""IT'S SHOWTIME
    STAY HERE DATA, LOAD = ioRead("{data}")
    WHAT IF THIS IS A DREAM LOAD != NO CHANCE
        HASTA LA VISTA, BABY 1
    STAY HERE W, OPEN = ioWriter("{output}")
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        HASTA LA VISTA, BABY 2
    LIQUID METAL I = 0
    REPEAT I < {count}
        {operation}
            HASTA LA VISTA, BABY 3
        I += 1
    WHAT IF THIS IS A DREAM ioClose(W) != NO CHANCE
        ioStatus(4)
""")
        binaries = []
        for i, compiler in enumerate(sys.argv[1:]):
            exe = root / f"prog{i}"
            code = subprocess.check_output([compiler, "emit-c", source])
            subprocess.run(["cc", "-std=c17", "-O2", "-x", "c", "-", "-o", exe],
                           input=prefix + code + suffix, check=True)
            counts = []
            for _ in range(3):
                output.unlink(missing_ok=True)
                signals, configs, calls = map(int, subprocess.check_output([exe], timeout=30).split())
                assert (signals, configs) == ((0, 1) if i else (2*(count+1), 0))
                assert output.read_bytes() == expected
                counts.append(calls)
            print(call, size, i, signals, configs, counts, len(code), flush=True)
            if not i:
                baseline = counts
            elif size == 4:
                assert max(counts) < min(baseline) - count
            run([compiler, "build", source, "-o", exe, "--release"], b"")
            binaries.append(exe)
        samples = [[], []]
        for pair in range(10):
            for i in (pair % 2, 1 - pair % 2):
                output.unlink()
                elapsed = run([binaries[i]], b"")
                assert output.read_bytes() == expected
                if pair:
                    samples[i].append(elapsed)
        before, after = map(stats, samples)
        print(call, size, before, after, "warning", slow(before, after), flush=True)
