"""Check stack guards in native task programs and optionally time a compiler pair."""
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "tools"))
import bench


step = """LEARN IT WELL STEP(N: int) int
    TAKE IT BACK N + 1

"""
entry = """IT'S SHOWTIME
    HE HAD TO SPLIT
        STAY HERE ANSWER = STEP(41)
    TALK TO THE HAND ANSWER
"""


def run(*args, rc=0):
    result = subprocess.run(args, cwd=folder, capture_output=True, timeout=30)
    assert result.returncode == rc and (rc or not result.stderr), result
    return result


def emit(driver, program):
    path.write_text(program)
    run(driver, "fmt", path, "--check")
    assert run(driver, "fmt", path, "--stdout").stdout == program.encode()
    return run(driver, "emit-c", path).stdout.decode()


def guards(program, expected):
    code = emit(candidate, program)
    parts = code.split("restart: ;")
    checks = [part.count("if (stackLow(") for part in parts[:-1]]
    assert checks == expected, checks
    return code


def check():
    guards(step + "IT'S SHOWTIME\n    TALK TO THE HAND STEP(41)\n", [True])
    guards(step + """LEARN IT WELL APPLY(F: (int) => int, N: int) int
    TAKE IT BACK F(N)

""" + entry.replace("STEP(41)", "STEP(APPLY(STEP, 40))"), [True, True])
    assert run(candidate, "run", path).stdout == b"42\n"

    mutual = """LEARN IT WELL LEFT(N: int) int
    TAKE IT BACK 1 + RIGHT(N - 1)

LEARN IT WELL RIGHT(N: int) int
    WHAT IF THIS IS A DREAM N <= 0
        TAKE IT BACK 0
    TAKE IT BACK 1 + LEFT(N - 1)

"""
    guards(mutual + entry.replace("STEP(41)", "LEFT(10000000)"), [True, True])
    p = run(candidate, "run", path, rc=1)
    assert not p.stdout and p.stderr in (b"line 1: task stack exhausted\n",
                                         b"line 4: task stack exhausted\n"), p

    # A chain of tiny, single-return functions still needs every intermediate check.
    depth = 256
    calls = "".join(f"LEARN IT WELL LINK{i}(N: int) int\n"
                    f"    TAKE IT BACK LINK{i+1}(N)\n\n" for i in range(depth))
    calls += step.replace("STEP", f"LINK{depth}") + entry.replace("STEP", "LINK0")
    code = guards(calls, [True] * depth + [False])
    # Force those guarded frames to consume a worker stack before the leaf.
    pad = "restart: ; volatile unsigned char pad[65536]; pad[0] = 0;"
    (folder / "chain.c").write_text(code.replace("restart: ;", pad, depth))
    run("cc", "-O0", "-std=c17", "chain.c", "-o", "chain")
    p = run("./chain", rc=1)
    assert not p.stdout and p.stderr in {
        f"line {1+i*3}: task stack exhausted\n".encode() for i in range(depth)}, p

    for n in (8, 9):
        args = ", ".join(["N: int"] + ["_: int"] * (n - 1))
        values = ", ".join(["41"] * n)
        guards(step.replace("N: int", args) + entry.replace("41", values), [n > 8])
    for n in (128, 129):
        expression = "N + " + "1" * (n - 125) + " + 1" * 30
        guards(step.replace("N + 1", expression) + entry, [n > 128])
    guards(step.replace("    TAKE", "    STAY HERE _ = N\n    TAKE") + entry, [True])
    guards(step + entry.replace("41", "9223372036854775807"), [False])
    p = run(candidate, "run", path, rc=1)
    assert not p.stdout and b"overflow" in p.stderr, p


def measure(drivers):
    functions = (root / "examples/functions/recursion.arn").read_text().split("IT'S SHOWTIME")[0]
    count = functions + """IT'S SHOWTIME
    LIQUID METAL SUM = 0
    REPEAT SUM < 3000000
        SUM += COUNT(1000)
    TALK TO THE HAND SUM
"""
    leaf = step + """LEARN IT WELL ADVANCE(N: int) int
    LIQUID METAL SUM = 0
    REPEAT SUM < N
        SUM = STEP(SUM)
    TAKE IT BACK SUM

""" + entry.replace("STEP(41)", "ADVANCE(3000000)")
    for name, program in (("STEP", leaf), ("COUNT", count)):
        binaries = [folder / f"app{i}" for i in range(2)]
        for driver, binary in zip(drivers, binaries):
            emit(driver, program)
            run(driver, "build", path, "-o", binary)
            bench.run([binary], b"3000000\n")
        times = [[], []]
        for i in range(9):
            for j in (i % 2, 1 - i % 2):
                times[j].append(bench.run([binaries[j]], b"3000000\n"))
        pair = list(map(bench.stats, times))
        print(name, pair, "warning", bench.slow(*pair))


with tempfile.TemporaryDirectory() as directory:
    folder = Path(directory)
    path = folder / "main.arn"
    compilers = [Path(s).resolve() for s in sys.argv[1:]]
    candidate = compilers[-1]
    check()
    if len(compilers) == 2:
        measure(compilers)
