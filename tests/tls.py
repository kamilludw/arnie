"""Check native HTTPS diagnostics, evaluation and argument limits."""
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "main.arn"
    call = 'ioHttpsGet(1, "/", "ca.pem", 100)'
    for stmt, code in [
        ("STAY HERE _, _ = " + call.replace('"ca.pem"', '1'), "E010"),
        ("STAY HERE _, _ = ioHttpsGet(1)", "E021"),
        ("STAY HERE DATA, _ = " + call, "E020"),
        ("STAY HERE DATA, E = " + call + "\n    TALK TO THE HAND DATA", "E010"),
        ("STAY HERE _, _ = " + call, "E018"),
    ]:
        prefix, suffix = "IT'S SHOWTIME\n    ", "\n"
        if code == "E018":
            prefix = "LEARN IT WELL PURE() int\n    "
            suffix = "\n    TAKE IT BACK 1\n\nIT'S SHOWTIME\n    TALK TO THE HAND PURE()\n"
        path.write_text(prefix + stmt + suffix)
        p = subprocess.run([compiler, "check", path], capture_output=True, text=True)
        assert p.returncode == 1 and code in p.stderr, p

    path.write_text("""DO IT LEARN IT WELL ARG(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

IT'S SHOWTIME
    STAY HERE _, BAD = ioHttpsGet(ARG(0), "/", "ca.pem", ARG(3))
    WHAT IF THIS IS A DREAM BAD != NO CHANCE
        TALK TO THE HAND BAD == IoError.Argument
    STAY HERE _, EMPTY = ioHttpsGet(1, "/", "", 1)
    WHAT IF THIS IS A DREAM EMPTY != NO CHANCE
        TALK TO THE HAND EMPTY == IoError.Argument
    STAY HERE _, PATH = ioHttpsGet(1, "//remote", "ca.pem", 1)
    WHAT IF THIS IS A DREAM PATH != NO CHANCE
        TALK TO THE HAND PATH == IoError.Argument
    STAY HERE _, TIME = ioHttpsGet(65535, "/", "ca.pem", 0)
    WHAT IF THIS IS A DREAM TIME != NO CHANCE
        TALK TO THE HAND TIME == IoError.Timeout
""")
    c = path.with_suffix(".c")
    with c.open("wb") as out:
        subprocess.run([compiler, "emit-c", path], stdout=out, check=True)
    exe = path.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", c, "-lcurl", "-o", exe], check=True)
    p = subprocess.run([exe], capture_output=True, check=True)
    assert p.stdout == b"0\n3\n" + 4*b"AFFIRMATIVE\n" and not p.stderr, p

    if compiler.name == "arnie":
        import json
        path.write_text("""IT'S SHOWTIME
    STAY HERE _ = ioGzip(1, 2, 0, 0)
    STAY HERE _, _ = ioHttpsGet(1, "/", "ca.pem", 0)
""")
        args = [compiler, "build", path, "-o", exe]
        report = subprocess.check_output([*args, "--manifest"])
        assert json.loads(report)["toolchain"]["flags"][-2:] == ["-lz", "-lcurl"]
        manifest = path.with_suffix(".json")
        manifest.write_bytes(report)
        subprocess.run([*args, "--verify-manifest", manifest], check=True)

example = Path("examples/network/https.arn")
subprocess.run([compiler, "fmt", example, "--check"], check=True)
p = subprocess.run([compiler, "run", example], capture_output=True, check=True)
assert p.stdout == Path("tests/output/https.txt").read_bytes() and not p.stderr, p
