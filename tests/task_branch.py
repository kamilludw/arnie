"""Time a two-return helper on a task worker and check conservative fallbacks."""
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "tools"))
import bench

helper = """LEARN IT WELL BUMP(N: int) int
    WHAT IF THIS IS A DREAM N % 7 == 0
        TAKE IT BACK N + 3
    TAKE IT BACK N + 1

"""
worker = """WHAT THE HELL ARE YOU RESULT
    OK(int)

""" + helper + """LEARN IT WELL RUN(N: int) RESULT
    LIQUID METAL VALUE = 0
    LIQUID METAL I = 0
    REPEAT I < N
        VALUE = BUMP(VALUE)
        I += 1
    TAKE IT BACK RESULT.OK(VALUE)

IT'S SHOWTIME
    STAY HERE RESULTS = task.workers([3000000], 1, RUN)
    TALK TO THE HAND RESULTS[0] == RESULT.OK(4200000)
"""
entry = """IT'S SHOWTIME
    HE HAD TO SPLIT
        STAY HERE X = BUMP(7)
        STAY HERE Y = BUMP(8)
    TALK TO THE HAND X + Y
"""


def emit(program, driver):
    path.write_text(program)
    bench.run([driver, "fmt", path, "--stdout"], program.encode())
    return subprocess.check_output([driver, "emit-c", path], text=True, timeout=30)


def guards(program, expected):
    code = emit(program, compilers[-1])
    actual = [part.count("if (stackLow(") for part in code.split("restart: ;")[:-1]]
    assert actual == expected, actual


with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "main.arn"
    compilers = [Path(s).resolve() for s in sys.argv[1:]]
    guards(helper + entry, [False])
    bench.run([compilers[-1], "run", path], b"19\n")
    for expression in ("N % 7", "N + 3", "N + 1"):
        guards(helper.replace(expression, "BUMP(N)") + entry, [True])
    guards(helper.replace("N + 3", "N" + " + 1" * 29) + entry, [True])
    guards(worker, [False, True])
    binaries = []
    for i, driver in enumerate(compilers):
        emit(worker, driver)
        binary = path.parent / str(i)
        bench.run([driver, "build", path, "-o", binary, "--release"], b"")
        # Five steps advance 0, 3, 4, 5, 6 to 7. Repeat 600,000 times.
        bench.run([binary], b"AFFIRMATIVE\n")
        binaries.append(binary)
    if len(binaries) == 2:
        samples = [[], []]
        for i in range(9):
            for j in (i % 2, 1 - i % 2):
                samples[j].append(bench.run([binaries[j]], b"AFFIRMATIVE\n"))
        pair = list(map(bench.stats, samples))
        print("BUMP", pair, "warning", bench.slow(*pair))
