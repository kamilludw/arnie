"""Check immediate TCP reads on generated code. Optionally compare a tagged driver."""
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import run, slow, stats


def trace(compiler, path, baseline):
    path.write_text("""IT'S SHOWTIME
    STAY HERE _, ISSUE = ioTcpRead(0, 1, 0)
    WHAT IF THIS IS A DREAM ISSUE != NO CHANCE
        TALK TO THE HAND ISSUE == IoError.Argument
""")
    source = subprocess.check_output([compiler, "emit-c", path])
    run([compiler, "emit-c", path], source)
    path.with_suffix(".c").write_bytes(source)
    exe = path.parent / "probe"
    subprocess.run(["cc", "-std=c17", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", "-I", path.parent,
                    "tests/tcp_immediate.c", "-o", exe], check=True)
    result = subprocess.run([exe], check=True, capture_output=True, text=True, timeout=15)
    assert not result.stderr, result
    print(compiler, "clock_gettime poll recv")
    print(result.stdout, end="")
    counts = dict(listener="0 0 0", negative="0 0 0", oversize="0 0 0",
                  early="0 0 0", late="0 0 0", idle="3 1 0" if baseline else "0 0 1",
                  empty="0 0 0", deadline="5 2 1", retry="4 2 2", stale="0 0 0")
    for case in ("interrupted", "lost", "failed", "prefix", "data", "eof"):
        counts[case] = ("3 1 1" if case in ("interrupted", "lost") else "2 1 1") if baseline else "0 0 1"
    assert sorted(result.stdout.splitlines()) == sorted(f"{k} {v}" for k, v in counts.items())


def compare(compilers, path):
    path.write_text("""DO IT LEARN IT WELL COUNT() int
    STAY HERE H, OPEN = ioTcpListen(0)
    WHAT IF THIS IS A DREAM OPEN != NO CHANCE
        TAKE IT BACK -1
    STAY HERE PORT, QUERY = ioTcpPort(H)
    WHAT IF THIS IS A DREAM QUERY != NO CHANCE
        TAKE IT BACK -2
    STAY HERE _, CONNECT = ioTcpConnect(PORT, 2000)
    WHAT IF THIS IS A DREAM CONNECT != NO CHANCE
        TAKE IT BACK -3
    STAY HERE S, ACCEPT = ioTcpAccept(H, 2000)
    WHAT IF THIS IS A DREAM ACCEPT != NO CHANCE
        TAKE IT BACK -4
    LIQUID METAL N = 0
    REPEAT N < 100000
        STAY HERE _, ISSUE = ioTcpRead(S, 1, 0)
        WHAT IF THIS IS A DREAM ISSUE == NO CHANCE
            TAKE IT BACK -5
        WHAT IF THIS IS A DREAM ISSUE != IoError.Timeout
            TAKE IT BACK -6
        N += 1
    TAKE IT BACK N

IT'S SHOWTIME
    TALK TO THE HAND COUNT()
""")
    expected = b"100000\n"
    binaries = []
    for i, compiler in enumerate(compilers):
        exe = path.with_name(f"idle{i}")
        code = subprocess.check_output([compiler, "emit-c", path])
        run([compiler, "emit-c", path], code)
        run([compiler, "build", path, "-o", exe, "--release"], b"")
        run([exe], expected)
        print(compiler, "C bytes", len(code), "executable", exe.stat().st_size)
        binaries.append(exe)
    samples = [[], []]
    for pair in range(9):
        for i in (pair % 2, 1 - pair % 2):
            samples[i].append(run([binaries[i]], expected))
    before, after = map(stats, samples)
    print("idle", before, after, "warning", slow(before, after))


if len(sys.argv) not in (2, 3):
    sys.exit("usage: tcp_immediate.py [BASELINE] CANDIDATE")
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "main.arn"
    if len(sys.argv) == 3:
        trace(sys.argv[1], path, True)
    trace(sys.argv[-1], path, False)
    if len(sys.argv) == 3:
        compare(sys.argv[1:], path)
