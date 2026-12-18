"""Exercise the real relative-root commands in an isolated uppercase checkout."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def check(compiler, checkout, controls=False):
    def run(*args):
        return subprocess.run(args, cwd=checkout, capture_output=True, timeout=60)

    def regression():
        return run("sh", "tests/milestones/0.24.0.sh", compiler)

    def expect(p, data):
        if p.returncode or p.stderr or p.stdout != data:
            raise ValueError((p.args, p.returncode, p.stderr[:300], len(p.stdout)))

    seeds = checkout / "seed"
    bundle = (b"#ifdef ARNIE_SCANNER\n" + (seeds / "scanner.c").read_bytes()
              + b"#else\n" + (seeds / "driver.c").read_bytes() + b"#endif\n")
    expect(regression(), b"")
    rebuilt = run(compiler, "rebuild-c")
    expect(rebuilt, bundle)
    expect(run(compiler, "run", ROOT / "tools/target/read_id.arn"), b"42\n")
    public = run(compiler, "emit-c", "src/driver.arn")
    if public.returncode != 1 or public.stdout or b"E019" not in public.stderr:
        raise ValueError(("driver privacy", public.returncode, public.stderr[:150]))
    if controls:
        for unit in ("scanner", "driver"):
            seed = seeds / (unit + ".c")
            original = seed.read_bytes()
            try:
                seed.write_bytes(b"!" + original[1:])
                result = regression()
                if result.returncode != 2 or seed.name.encode() not in result.stdout + result.stderr:
                    raise ValueError(("seed tamper", unit, result.returncode, result.stdout[:150]))
            finally:
                seed.write_bytes(original)
            source = checkout / "src" / (unit + ".arn")
            original = source.read_bytes()
            try:
                source.write_bytes(b"IT'S SHOWTIME\n    TALK TO THE HAND MISSING\n")
                result = run(compiler, "rebuild-c")
                if (result.returncode != 1 or result.stdout or source.name.encode() not in result.stderr
                        or b"unknown name MISSING" not in result.stderr):
                    raise ValueError(("source tamper", unit, result.returncode, result.stderr[:150]))
            finally:
                source.write_bytes(original)
    return rebuilt.stdout


if __name__ == "__main__":
    sys.stdout.buffer.write(check(Path(sys.argv[1]), Path.cwd(), sys.argv[2:] == ["--controls"]))
