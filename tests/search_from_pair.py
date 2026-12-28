"""Check total allocation across a scan. Optionally time paired release programs."""
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import run, slow, stats

if len(sys.argv) not in (2, 3):
    sys.exit("usage: search_from_pair.py [BASELINE] CANDIDATE")

instrument = b"""
#define _POSIX_C_SOURCE 200809L
#include <stdlib.h>
#include <stdio.h>
static size_t calls, total;
static void *counted(size_t n) {
    ++calls;
    total += n;
    return malloc(n);
}
#define malloc counted
#define main app
"""
probe = b"""
#undef main
#include <assert.h>
int main(void) {
    int status = app();
    assert(!arc_live && !arc_bytes);
    fprintf(stderr,"cost %zu %zu %zu %zu %zu %zu\\n",
            calls,total,arc_allocations,match_bytes,match_steps,sizeof(String));
    return status;
}
"""


def measure(path, width, count):
    block = "a"*31 + "b"
    needle = block[-width:]
    data = block * count
    expected = "".join(f"{i*32-width}\n" for i in range(1, count+1)).encode()
    binaries = []
    for i, driver in enumerate(sys.argv[1:]):
        old = i == 0 and len(sys.argv) == 3
        search = "bytes.search(bytes.slice(B, FROM, bytes.length(B)), Q)" if old else "bytes.searchFrom(B, Q, FROM)"
        position = "FROM + POS" if old else "POS"
        path.write_text(f"""IT'S SHOWTIME
    STAY HERE B = bytes.encode("{data}")
    STAY HERE Q = bytes.encode("{needle}")
    LIQUID METAL FROM = 0
    REPEAT FROM < bytes.length(B)
        STAY HERE POS = {search}
        WHAT IF THIS IS A DREAM POS != NO CHANCE
            STAY HERE OFFSET: int = {position}
            TALK TO THE HAND OFFSET
            FROM = OFFSET + bytes.length(Q)
        I GUESS NOT
            FROM = bytes.length(B)
""")
        # An undersized suffix or invalid start must skip table construction.
        if not old and width > 16:
            with path.open("a") as f:
                for start in ("-1", "FROM - 1", "FROM", "FROM + 1"):
                    f.write(f"    STAY HERE _ = bytes.searchFrom(B, Q, {start})\n")
        code = subprocess.check_output([driver, "emit-c", path])
        exe = path.with_suffix(".probe")
        subprocess.run(["cc", "-std=c17", "-DARNIE_MATCH_STATS", "-DARNIE_ARC_STATS",
                        "-fsanitize=address,undefined", "-fno-sanitize-recover=all", "-x", "c", "-", "-o", exe],
                       input=instrument + code + probe, check=True)
        p = subprocess.run([exe], check=True, capture_output=True, timeout=15)
        assert p.stdout == expected, p
        cost = p.stderr.decode().splitlines()[-1].split()
        assert cost[0] == "cost", p
        calls, total, strings, tables, steps, header = map(int, cost[1:])
        copies = count-1 if old else 0
        prefixes = count if width > 16 else 0
        assert (strings, tables) == (copies, prefixes*width*8), cost
        assert calls == copies + prefixes, cost
        assert total == tables + copies*(header + 1) + 32*copies*(copies+1)//2, cost
        assert steps <= 2*(len(data) + count*width), cost
        if len(sys.argv) == 3:
            print(driver, width, count, "malloc calls", calls, "bytes", total)
            binary = path.with_suffix(f".{i}")
            run([driver, "build", path, "-o", binary, "--release"], b"")
            binaries.append(binary)

    if binaries:
        samples = [[], []]
        for pair in range(10):
            for i in (pair % 2, 1 - pair % 2):
                elapsed = run([binaries[i]], expected)
                if pair:
                    samples[i].append(elapsed)
        before, after = map(stats, samples)
        print(width, count, before, after, "warning", slow(before, after))


with tempfile.TemporaryDirectory() as d:
    for width in (1, 17):
        for count in (512, 1024):
            measure(Path(d) / "main.arn", width, count)
