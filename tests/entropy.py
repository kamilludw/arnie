"""Exercise emitted host reads, optionally timing real paired programs."""
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import run, slow, stats

program = """DO IT LEARN IT WELL COUNT() int
    LIQUID METAL I = 0
    REPEAT I < 100000
        STAY HERE N = random.entropy()
        WHAT IF THIS IS A DREAM N == NO CHANCE
            TAKE IT BACK -1
        WHAT IF THIS IS A DREAM N < 0
            TAKE IT BACK -2
        I += 1
    TAKE IT BACK I

IT'S SHOWTIME
    TALK TO THE HAND COUNT()
"""


def compare(compilers, path):
    binaries = []
    for i, compiler in enumerate(compilers):
        exe = path.with_name(f"draws{i}")
        code = subprocess.check_output([compiler, "emit-c", path])
        run([compiler, "emit-c", path], code)
        run([compiler, "build", path, "-o", exe, "--release"], b"")
        run([exe], b"100000\n")
        print(compiler, "C bytes", len(code), "executable", exe.stat().st_size)
        binaries.append(exe)
    samples = [[], []]
    for pair in range(9):
        for i in (pair % 2, 1 - pair % 2):
            samples[i].append(run([binaries[i]], b"100000\n"))
    before, after = map(stats, samples)
    print("entropy", before, after, "warning", slow(before, after))


with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    path = root / "main.arn"
    path.write_text(program)
    driver = sys.argv[-1]
    run([driver, "fmt", "--stdout", path], program.encode())
    code = subprocess.check_output([driver, "emit-c", path])
    run([driver, "emit-c", path], code)
    path.with_suffix(".c").write_bytes(code)
    subprocess.run(["cc", "-std=c17", "-O1", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", "-I", root, "tests/entropy.c",
                    "-o", root / "probe"], check=True)
    subprocess.run([root / "probe"], check=True, timeout=20)
    if len(sys.argv) == 3:
        compare(sys.argv[1:], path)
