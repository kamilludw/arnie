"""Count explicit payload transfers separately from timed native programs."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from call_updates import run


def workload(kind, n):
    if kind == "append":
        return f"""IT'S SHOWTIME
    LIQUID METAL DATA = bytes.encode("")
    REPEAT bytes.length(DATA) < {n}
        DATA = bytes.concat(DATA, bytes.encode("x"))
    TALK TO THE HAND DATA == bytes.encode("{'x' * n}")
""", b"AFFIRMATIVE\n"
    return f"""IT'S SHOWTIME
    LIQUID METAL DATA = bytes.encode("{'.' * n}")
    LIQUID METAL I = 0
    REPEAT I < {n}
        STAY HERE NEXT = bytes.write{kind}(DATA, I, 2, 16706)
        WHAT IF THIS IS A DREAM NEXT != NO CHANCE
            DATA = NEXT
        I += 2
    TALK TO THE HAND DATA == bytes.encode("{('AB' if kind == 'BE' else 'BA') * (n // 2)}")
""", b"AFFIRMATIVE\n"


def measure(compiler, path, program, expected, sanitize=False):
    path.write_text(program)
    run(compiler, "fmt", path, "--check")
    code = run(compiler, "emit-c", path)
    assert code == run(compiler, "emit-c", path)
    unit, exe = path.with_suffix(".c"), path.with_suffix("")
    unit.write_bytes(b"""#include <string.h>
static size_t copied;
static void *count_copy(void *d, const void *s, size_t n) {
    copied += n;
    return memcpy(d,s,n);
}
static void *count_move(void *d, const void *s, size_t n) {
    copied += n;
    return memmove(d,s,n);
}
#undef memcpy
#undef memmove
#define memcpy count_copy
#define memmove count_move
#define main entry
""" + code + b"""
#undef main
int main(void) {
    int status = entry();
    fprintf(stderr,"copied=%zu\\n",copied);
    return status;
}
""")
    flags = ["-fsanitize=address,undefined", "-fno-sanitize-recover=all"] if sanitize else []
    run("cc", "-std=c17", "-DARNIE_ARC_STATS", *flags, unit, "-o", exe)
    p = subprocess.run([exe], capture_output=True, timeout=60)
    assert p.returncode == 0 and p.stdout == expected, p
    counts = re.fullmatch(rb"ARC allocations=(\d+) live=0 live_bytes=0 retains=(\d+) releases=(\d+)\n"
                          rb"copied=(\d+)\n", p.stderr)
    assert counts, p
    allocations, retains, releases, copied = map(int, counts.groups())
    assert releases == retains + allocations, p
    return code, copied


def checks(compiler, path):
    measure(compiler, path, """DO IT LEARN IT WELL MARK(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

IT'S SHOWTIME
    LIQUID METAL B = bytes.concat(bytes.encode("a"), bytes.encode("b"))
    B = bytes.concat(B, B)
    B = bytes.concat(B, B)
    STAY HERE SNAP = B
    B = bytes.concat(B, bytes.slice(B, 2, 4))
    TALK TO THE HAND SNAP == bytes.encode("abababab")
    TALK TO THE HAND B == bytes.encode("ababababab")
    STAY HERE EARLY = bytes.writeLE(B, 0, 2, 16706)
    WHAT IF THIS IS A DREAM EARLY != NO CHANCE
        TALK TO THE HAND bytes.at(B, 0)
        B = EARLY
    STAY HERE OLD = B
    STAY HERE NEW = bytes.writeBE(B, 0, 2, 16706)
    WHAT IF THIS IS A DREAM NEW != NO CHANCE
        B = NEW
    TALK TO THE HAND bytes.at(OLD, 0)
    TALK TO THE HAND bytes.at(B, 0)
    LIQUID METAL X = bytes.concat(bytes.encode("a"), bytes.encode("b"))
    STAY HERE BAD = bytes.writeBE(X, -1, 2, 0)
    WHAT IF THIS IS A DREAM BAD != NO CHANCE
        X = BAD
    STAY HERE HIGH = bytes.writeLE(X, 9223372036854775807, 2, 0)
    WHAT IF THIS IS A DREAM HIGH != NO CHANCE
        X = HIGH
    STAY HERE LARGE = bytes.writeBE(X, 0, 1, 256)
    WHAT IF THIS IS A DREAM LARGE != NO CHANCE
        X = LARGE
    TALK TO THE HAND X == bytes.encode("ab")
    STAY HERE GOOD = bytes.writeLE(X, MARK(0), MARK(2), MARK(bytes.at(X, 1)))
    WHAT IF THIS IS A DREAM GOOD != NO CHANCE
        X = GOOD
    TALK TO THE HAND bytes.at(X, 0)
    TALK TO THE HAND bytes.at(X, 1)
""", b"AFFIRMATIVE\nAFFIRMATIVE\n97\n66\n65\nAFFIRMATIVE\n0\n2\n98\n98\n0\n", True)
    for kind in ("append", "BE", "LE"):
        _, copied = measure(compiler, path, *workload(kind, 256), True)
        assert copied <= 512, (kind, copied)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as root:
        checks(Path(sys.argv[1]).resolve(), Path(root) / "main.arn")
