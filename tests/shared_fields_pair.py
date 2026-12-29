"""Count real worker ARC operations separately from paired release timings."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import bench


def source(width, total):
    return """WHAT'S IN THIS ROW
    ITEMS: [int]

WHAT'S IN THIS BOOK
    ROWS: [ROW]

LEARN IT WELL READ(B: BOOK, N: int) int
    LIQUID METAL SUM = 0
    LIQUID METAL I = 0
    REPEAT I < N
        SUM += B.ROWS[0].ITEMS[I % list.length(B.ROWS[0].ITEMS)]
        I += 1
    TAKE IT BACK SUM

IT'S SHOWTIME
    STAY HERE B = BOOK(ROWS = [ROW(ITEMS = [1, 3, 5, 7])])
    HE HAD TO SPLIT
""" + "".join(f"        STAY HERE X{i} = READ(B, {total // width})\n" for i in range(width)) + (
        "    TALK TO THE HAND " + " + ".join(f"X{i}" for i in range(width)) + "\n")


def count(driver, width):
    # Count increments and decrements, including the record parameter's
    # one retain/release pair per worker. Avoid built-in inline-only stats.
    path.write_text(source(width, 256))
    bench.run([driver, "fmt", path, "--stdout"], path.read_bytes())
    code = subprocess.check_output([driver, "emit-c", path], text=True)
    assert code == subprocess.check_output([driver, "emit-c", path], text=True)
    def inject(marker, text):
        nonlocal code
        assert code.count(marker) == 1, marker
        code = code.replace(marker, marker + "\n" + text)
    code = "static _Thread_local int adds, drops, active;\n" + code
    inject("static void *threadCall(void *data) {", "active = 1;")
    inject("Storage *s = a.store;\nif (!s || !s->refs) return;", "if (active) { if (retain) adds++; else drops++; }")
    inject("else t->fn(t->data);", 'printf("worker %d %d\\n",adds,drops);')
    binary = path.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-pthread", "-x", "c", "-", "-o", binary],
                   text=True, input=code, check=True)
    result = subprocess.run([binary], env=dict(os.environ, ARNIE_TASK_TRACE="1"), timeout=10,
                            capture_output=True, text=True, check=True)
    assert result.stderr.count(" call thread\n") == width, result
    lines = result.stdout.splitlines()
    assert len(lines) == width + 1 and lines[-1] == "1024", result
    assert len(set(lines[:-1])) == 1, result
    print(driver, width, lines[0], flush=True)
    return lines[0]


with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "main.arn"
    drivers = [Path(name).resolve() for name in sys.argv[1:]]
    for width in (1, 2, 4, 8):
        counts = [count(driver, width) for driver in drivers]
        assert counts[-1] == "worker 1 1", counts
        if len(drivers) == 1:
            continue
        total = 1048576
        expected = f"{total * 4}\n".encode()
        path.write_text(source(width, total))
        programs = []
        for j, driver in enumerate(drivers):
            binary = path.parent / str(j)
            bench.run([driver, "build", path, "-o", binary, "--release"], b"")
            bench.run([binary], expected)
            programs.append(binary)
        samples = [[], []]
        for i in range(9):
            for j in (i % 2, 1 - i % 2):
                samples[j].append(bench.run([programs[j]], expected))
        pair = list(map(bench.stats, samples))
        print(width, pair, "warning", bench.slow(*pair))
