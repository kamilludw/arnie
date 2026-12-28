"""Compare partial-line writes, verify exact bytes and count stdio submissions."""
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import run, slow, stats

if len(sys.argv) != 3:
    sys.exit("usage: output_fragments_pair.py BASELINE CANDIDATE")

probe = rb"""
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
static size_t writes, flushes;
#define fwrite(p,n,c,f) (writes++,fwrite(p,n,c,f))
#define fflush(f) (flushes++,fflush(f))
#define main program
"""
report = rb"""
#undef main
int main(int argc, char **argv) {
    int status = program(argc,argv);
    fprintf(stderr,"%zu %zu\n",writes,flushes);
    return status;
}
"""

with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    source = root / "main.arn"
    count = 65536
    expected = b"a\0b!" * count
    for buffered in (False, True):
        binaries = []
        for index, compiler in enumerate(sys.argv[1:]):
            fragment = index and buffered
            operation = "ioStdoutFragment" if fragment else "ioStdout"
            source.write_text(f"""IT'S SHOWTIME
    STAY HERE DATA = bytes.encode("a\\0b!")
    LIQUID METAL I = 0
    REPEAT I < {count}
        WHAT IF THIS IS A DREAM {operation}(DATA) != NO CHANCE
            HASTA LA VISTA, BABY 1
        I += 1
""" + ("""    WHAT IF THIS IS A DREAM ioStdoutFlush() != NO CHANCE
        ioStatus(1)
""" if fragment else ""))
            binary = root / f"program{index}"
            code = subprocess.check_output([compiler, "emit-c", source])
            subprocess.run(["cc", "-std=c17", "-O2", "-x", "c", "-", "-o", binary],
                           input=probe + code + report, check=True)
            p = subprocess.run([binary], capture_output=True, check=True, timeout=30)
            assert p.stdout == expected and p.stderr == (b"32 33\n" if fragment else b"65536 65536\n"), p.stderr
            print(operation, p.stderr.decode().strip(), len(code), flush=True)
            run([compiler, "build", source, "-o", binary, "--release"], b"")
            binaries.append(binary)
        samples = [[], []]
        for pair in range(10):
            for i in (pair % 2, 1 - pair % 2):
                elapsed = run([binaries[i]], expected)
                if pair:
                    samples[i].append(elapsed)
        before, after = map(stats, samples)
        print(operation, before, after, "warning", slow(before, after), flush=True)
