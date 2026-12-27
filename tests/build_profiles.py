"""Check native flag selection, checked failures and cross-profile execution."""
import json
from multiprocessing.pool import ThreadPool
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

compiler = None
profiles = {"--debug": "-O0", "--release": "-O2"}


def observe(*cmd, **kwargs):
    p = subprocess.run(cmd, capture_output=True, stdin=subprocess.DEVNULL, timeout=60, **kwargs)
    return p.returncode, p.stdout, p.stderr


def focused(root):
    binaries = []
    for name in ("first", "second"):
        folder = root / name
        folder.mkdir()
        shutil.copyfile("examples/runtime/contract.arn", folder / "main.arn")
        assert observe(compiler, "build", "main.arn", "-o", "app", "--release",
                       cwd=folder) == (0, b"", b"")
        binaries.append((folder / "app").read_bytes())
    assert binaries[0] == binaries[1]
    source, exe = root / "probe.arn", root / "probe"
    source.write_text("IT'S SHOWTIME\n    TALK TO THE HAND 42\n")
    build = [compiler, "build", source, "-o", exe]
    for args in [("--debug", "--release"), ("--release", "--release"),
                 ("--debug", "--profile"), ("--fast",)]:
        status, out, err = observe(*build, *args)
        assert status == 2 and not out and b"usage:" in err and not exe.exists(), args
    cc = root / "cc"
    cc.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$LOG"\nexec "$REAL_CC" "$@"\n')
    cc.chmod(0o700)
    env = dict(os.environ, LOG=str(root / "flags"), REAL_CC=shutil.which("cc"),
               PATH=str(root) + os.pathsep + os.environ["PATH"])
    for mode, flag in profiles.items():
        assert observe(*build, mode, env=env) == (0, b"", b"")
        assert [s for s in (root / "flags").read_text().splitlines() if s.startswith("-O")] == [flag]
        assert observe(exe) == (0, b"42\n", b"")
        assert observe(compiler, "build", source, "-o", mode, cwd=root) == (0, b"", b"")
        assert observe(root / mode) == (0, b"42\n", b"")
        (root / mode).unlink()
        for option in ("--cache", "--rebuild"):
            assert observe(*build, option, mode, "--debug", cwd=root) == (0, b"", b"")
            assert (root / mode).is_dir()
        shutil.rmtree(root / mode)
        assert observe(*build, "--jobs", mode, cwd=root)[0] == 2
        if "--manifest" in sys.argv:
            args = [*build, "--cache", root / "cache", "--jobs", "2"]
            status, out, err = observe(*args, mode, "--manifest")
            assert status == 0 and not err, err
            report = json.loads(out)
            assert flag in report["toolchain"]["flags"]
            saved = root / mode
            saved.write_bytes(out)
            assert observe(*args, mode, "--verify-manifest", mode, cwd=root) == (0, b"", b"")
            other = next(p for p in profiles if p != mode)
            assert observe(*args, other, "--verify-manifest", saved) == (
                1, b"", b"manifest mismatch: toolchain\n")
            if mode == "--release":
                assert observe(*args, "--manifest") == (0, out, b"")
    for expr, diagnostic in [("9223372036854775807 + I", "integer overflow"),
                             ("1 / (I - I)", "division by zero"),
                             ("[42][I]", "list range out of bounds")]:
        source.write_text("IT'S SHOWTIME\n    LIQUID METAL I = 1\n    TALK TO THE HAND " + expr + "\n")
        for mode in profiles:
            assert observe(*build, mode) == (0, b"", b"")
            assert observe(exe) == (1, b"", f"line 3: {diagnostic}\n".encode()), (mode, expr)
    for body, code in [("TALK TO THE HAND (1", b"E005"), ("STAY HERE X: int = NEGATIVE", b"E010")]:
        source.write_text("IT'S SHOWTIME\n    " + body + "\n")
        expected = observe(compiler, "check", source)
        assert expected[0] == 1 and code in expected[2], expected
        for mode in profiles:
            assert observe(*build, mode) == expected


def compile_profiles(folder, source):
    folder.mkdir()
    driver = [compiler] if source.parts[0] == "examples" else [compiler, "--legacy-names"]
    results = []
    for mode in profiles:
        result = observe(*driver, "build", source, "-o", folder / mode, mode)
        assert result[0] in (0, 1), (source, mode, result)
        results.append(result)
    assert results[0] == results[1], (source, results)
    return source, folder, driver, results[0]


def compare_profile_runs(source, folder, driver, result):
    options = {}
    if source == Path("examples/processes/inherit.arn"):
        options["env"] = {"ARNIE_SAMPLE": "spring"}
    if result[0] == 1:
        assert result == observe(*driver, "run", source, **options), source
        return False
    assert result == (0, b"", b""), (source, result)
    args = ["examples/hello.arn"] if source == Path("src/scanner.arn") else []
    runs = [observe(folder / mode, *args, **options) for mode in profiles]
    status = 2 if source == Path("examples/cli/greet.arn") else 0
    assert runs[0] == runs[1] and runs[0][0] == status, (source, runs)
    return True


def corpus(root):
    accepted = rejected = 0
    sources = [p for folder in ("examples", "src", "tests/legacy")
               for p in sorted(Path(folder).rglob("*.arn"))]
    workers = 4
    with ThreadPool(workers) as pool:
        for start in range(0, len(sources), workers):
            with tempfile.TemporaryDirectory(dir=root) as batch:
                jobs = []
                for index, source in enumerate(sources[start:start + workers]):
                    folder = Path(batch) / str(index)
                    jobs.append(pool.apply_async(compile_profiles, (folder, source)))
                # Finish the batch before running programs that can share files or sockets.
                # Wait even on failure so cleanup cannot race a sibling compiler.
                for job in jobs:
                    job.wait()
                builds = [job.get() for job in jobs]
                for build in builds:
                    if compare_profile_runs(*build):
                        accepted += 1
                    else:
                        rejected += 1
                    if (accepted + rejected) % 50 == 0:
                        print(f"Profiles: {accepted + rejected}/{len(sources)}", flush=True)
    print(f"{accepted} matching programs, {rejected} matching rejections")


def measure(root):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from tools.bench import kernel, run, stats
    source, answer = kernel(3_000_000, uppercase=True)
    path = root / "kernel.arn"
    path.write_text(source)
    samples = {mode: [] for mode in profiles}
    for mode in profiles:
        run([compiler, "build", path, "-o", root / mode, mode], b"")
        run([root / mode], answer)
    for i in range(9):
        for mode in (profiles if i % 2 == 0 else reversed(profiles)):
            samples[mode].append(run([root / mode], answer))
    for mode in profiles:
        times = stats(samples[mode])
        print(mode, (root / mode).stat().st_size, times, 3000 / times["median_ms"], "Msteps/s")


if __name__ == "__main__":
    compiler = Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        focused(root)
        if "--corpus" in sys.argv:
            corpus(root)
        if "--measure" in sys.argv:
            measure(root)
