"""Run from the repository root with the previous and current compiler paths."""
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, "tools")
from bench import rss, run


def compare(folder, shared):
    source = Path("examples/growth.arn").read_text()
    answer = Path("tests/output/growth.txt").read_bytes()
    if not shared:
        source = source.replace("    xs = list.append(xs, -1)\n", "").split("    TALK TO THE HAND xs[100000]")[0]
        answer = answer.removesuffix(b"-1\n")
    path = folder / "input.arn"
    path.write_text(source)
    programs = []
    for compiler in sys.argv[1:]:
        binary = folder / str(len(programs))
        c = binary.with_suffix(".c")
        code = subprocess.check_output([compiler, "emit-c", path], text=True)
        c.write_text(code)
        subprocess.run(["cc", "-std=c17", "-O2", c, "-o", binary], check=True)
        programs.append(binary)
        # Count explicit copies in list_copy in both generated runtimes.
        marker = "if (s->used) memcpy(s->items,"
        assert code.count(marker) == 1
        c.write_text(code.replace(marker, 'fprintf(stderr,"%zu%c",s->used*width,10); ' + marker))
        probe = folder / "probe"
        subprocess.run(["cc", "-std=c17", "-O2", c, "-o", probe], check=True)
        result = subprocess.run([probe], capture_output=True, check=True)
        assert result.stdout == answer
        print(compiler, "shared", shared, "copied bytes", sum(map(int, result.stderr.split())))
    times = {p: [] for p in programs}
    for i in range(10):
        for p in programs[::1 if i % 2 else -1]:
            ms = run([p], answer)
            if i:
                times[p].append(ms)
    for p, samples in times.items():
        print(p.name, samples, statistics.median(samples), "RSS", rss([p]))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        for shared in (False, True):
            compare(Path(directory), shared)
