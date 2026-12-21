"""Time complete native builds of breadth-first binary module trees."""
import argparse
import json
from pathlib import Path
import resource
from statistics import median
import subprocess
import tempfile
import time


# Advisory millisecond budgets for median native builds on the reference Mac.
BUDGETS = {
    100: dict(cold=130, warm=100, edit=90, parallel=170),
    1000: dict(cold=750, warm=400, edit=420, parallel=1100),
    10000: dict(cold=7000, warm=3900, edit=3800, parallel=11000),
}


def generate(root, size):
    for i in range(size):
        children = range(2*i+1, min(2*i+3, size))
        directory = root / f"M{i}" if i else root
        directory.mkdir(exist_ok=True)
        imports = "".join(f"I HAVE DETAILED FILES M{k}\n" for k in children)
        total = "1" + "".join(f" + M{k}.COUNT{k}()" for k in children)
        head = (f"## Count this subtree.\nTURN IT ON LEARN IT WELL COUNT{i}() int\n    TAKE IT BACK "
                if i else "IT'S SHOWTIME\n    TALK TO THE HAND ")
        (directory / "main.arn").write_text(imports + head + total + "\n")
    return root / f"M{size-1}/main.arn"


def sample(cli, root, size):
    def run(*args, error=None, stats=b""):
        p = subprocess.run(args, cwd=root, capture_output=True, timeout=180)
        if error:
            assert p.returncode == 1 and error in p.stderr and not p.stdout, p
        else:
            assert p.returncode == 0 and p.stderr == stats, p
        return p.stdout

    leaf = generate(root, size)
    cache = ("--cache", "cache")
    times = {}
    for stage in ("cold", "warm", "edit", "parallel"):
        parallel = stage == "parallel"
        options = ("--jobs", "4", "--stats") if parallel else cache
        start = time.perf_counter_ns()
        assert run(cli, "build", "main.arn", "-o", "app", *options,
                   stats=b'{"peak_jobs":4}\n' if parallel else b"") == b""
        times[stage] = round((time.perf_counter_ns()-start)/1e6, 3)
        edited = stage in ("edit", "parallel")
        assert run("./app") == f"{size+edited}\n".encode()
        if stage == "cold":
            hits = b"hit root\n" + b"".join(f"hit M{i}\n".encode() for i in range(1, size))
            assert run(cli, "explain", "main.arn", *cache) == hits
            entries = list((root / "cache").glob("*.body"))
            assert len(entries) == size
            assert sum(f.stat().st_size for f in entries) < 1024*size
        if stage == "warm":
            leaf.write_text(leaf.read_text().replace("BACK 1", "BACK 2"))
            assert run(cli, "explain", "main.arn", *cache) == hits.replace(
                f"hit M{size-1}\n".encode(), f"miss M{size-1}\n".encode())
    if size == 10000:
        (leaf.parent / "extra.arn").touch()
        run(cli, "check", "main.arn", error=b"E008: module graph exceeds 10000 files")
        (leaf.parent / "extra.arn").unlink()
        leaf.write_text("I HAVE DETAILED FILES EXTRA\n" + leaf.read_text())
        run(cli, "check", "main.arn", error=b"E008: module graph exceeds 10000 modules")
    else:
        serial = run(cli, "emit-c", "main.arn")
        assert serial == run(cli, "emit-c", "main.arn", "--jobs", "4")
        leaf.write_text(f"I HAVE DETAILED FILES M{(size-2)//2}\n" + leaf.read_text())
        run(cli, "check", "main.arn", error=b"E009: import cycle")
    return times


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("compiler", type=Path)
    parser.add_argument("--measure", action="store_true")
    args = parser.parse_args()
    soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    resource.setrlimit(resource.RLIMIT_NOFILE, (min(soft, 128), hard))
    for size in ((100, 1000, 10000) if args.measure else (129,)):
        samples = []
        for _ in range(3 if args.measure else 1):
            with tempfile.TemporaryDirectory() as d:
                result = sample(args.compiler.resolve(), Path(d), size)
                print(json.dumps(dict(modules=size, ms=result)), flush=True)
                samples.append(result)
        medians = {k: median(s[k] for s in samples) for k in samples[0]}
        print("median ms", medians, flush=True)
        for stage, budget in BUDGETS.get(size, {}).items():
            if medians[stage] > budget:
                print(f"WARNING: {size} modules, {stage} exceeds {budget} ms", flush=True)
