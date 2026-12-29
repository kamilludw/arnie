"""Pair release reads around growth boundaries with separately metered allocation peaks."""
from pathlib import Path
import subprocess
import sys
import tempfile

from small_allocations import meter

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import rss, run, slow, stats


def build(root, compiler, index):
    program = root / "read.arn"
    program.write_text(f"""IT'S SHOWTIME
    STAY HERE DATA, ERR = ioRead("{root / 'data'}")
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND bytes.length(DATA)
        WHAT IF THIS IS A DREAM bytes.length(DATA) > 0
            TALK TO THE HAND bytes.at(DATA, bytes.length(DATA) - 1)
    I GUESS NOT
        ioStatus(1)
""")
    exe = root / f"read{index}"
    probe = root / f"probe{index}"
    run([compiler, "build", program, "-o", exe, "--release"], b"")
    code = subprocess.check_output([compiler, "emit-c", program])
    run([compiler, "emit-c", program], code)
    print(compiler, "generated C", len(code), "executable", exe.stat().st_size)
    unit = "#define _POSIX_C_SOURCE 200809L\n" + meter + "\n#define main program\n" + code.decode()
    unit += r"""
#undef main
int main(int argc, char **argv) {
    int rc=program(argc,argv);
    assert(!live);
    printf("%zu %zu\n",requests,peak);
    return rc;
}
"""
    subprocess.run(["cc", "-std=c17", "-x", "c", "-", "-o", probe],
                   input=unit, text=True, check=True)
    return exe, probe


def measure(root, builds, n):
    (root / "data").write_bytes((bytes(range(256)) * ((n+255)//256))[:n])
    expected = f"{n}\n".encode()
    if n:
        expected += f"{(n-1)%256}\n".encode()
    print("bytes", n)
    for exe, probe in builds:
        run([exe], expected)
        p = subprocess.run([probe], check=True, capture_output=True)
        assert not p.stderr and p.stdout.startswith(expected), p
        requests, peak = map(int, p.stdout[len(expected):].split())
        print(exe.name, "requests", requests, "peak", peak, "rss", rss([exe]))
    samples = [[], []]
    for pair in range(9):
        for i in (pair%2, 1-pair%2):
            samples[i].append(run([builds[i][0]], expected))
    before, after = map(stats, samples)
    print(before, after, "warning", slow(before, after))


if len(sys.argv) != 3:
    sys.exit("usage: file_read_pair.py BASELINE CANDIDATE")
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    builds = [build(root, c, i) for i, c in enumerate(sys.argv[1:])]
    for n in (0, 8191, 8192, 8193, 8388607, 8388608, 8388609):
        measure(root, builds, n)
