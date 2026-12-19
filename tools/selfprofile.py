"""Compare serial compiler translations with the frozen self-check bootstrap."""
import hashlib
import json
from pathlib import Path
import platform
import subprocess as sp
import tempfile
import time

from tools import bench, selfcheck


def validate(result, expected):
    if result != expected:
        raise ValueError("self-build status, output or diagnostic mismatch")


def invoke(cmd):
    start = time.perf_counter_ns()
    p = sp.run(cmd, capture_output=True, timeout=60)
    elapsed = (time.perf_counter_ns() - start) / 1e6
    return (p.returncode, p.stdout, p.stderr), round(elapsed, 4)


def measure(compilers, mode, source, error=None):
    commands = {name: [exe, *(["--legacy-names"] if name == "candidate" else []), mode, source] for name, exe in compilers.items()}
    expected, _ = invoke(commands["bootstrap"])
    status, out, err = expected
    if error:
        if status != 1 or out or error not in err:
            raise ValueError(err)
    elif status or err or not out:
        raise ValueError(err)
    samples = {name: [] for name in commands}
    for i in range(10):
        for name in list(commands)[::(-1 if i % 2 else 1)]:
            result, elapsed = invoke(commands[name])
            validate(result, expected)
            if i:
                samples[name].append(elapsed)
    report = {name: bench.stats(times) for name, times in samples.items()}
    report["status"] = status
    report["entry_bytes"] = source.stat().st_size
    if error:
        report["code"] = error.decode()
    else:
        report["c_sha256"] = hashlib.sha256(out).hexdigest()
        report["c_bytes"] = len(out)
        for name, command in commands.items():
            report[name]["peak_rss_bytes"] = bench.rss(command)
        profiles = []
        for _ in range(9):
            (rc, generated, profile), _ = invoke(commands["candidate"] + ["--profile"])
            validate((rc, generated, b""), expected)
            profiles.append(json.loads(profile))
        report["profiles"] = profiles
    return report


def main():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        archive = sp.check_output(["git", "archive", selfcheck.BASE])
        sp.run(["tar", "-xf", "-"], cwd=base, input=archive, check=True)
        sp.run(["make", "build/bootstrap"], cwd=base, check=True)
        compilers = dict(bootstrap=base / "build/bootstrap", candidate=Path("build/arnie"))
        report = dict(host=platform.system() + " " + platform.release() + " " + platform.machine(),
                      cc=sp.check_output(["cc", "--version"], text=True).splitlines()[0],
                      bootstrap=selfcheck.BASE, version=Path("VERSION").read_text().strip(),
                      sha256={k: hashlib.sha256(p.read_bytes()).hexdigest()
                              for k, p in compilers.items()})
        for unit, mode in (("scanner", "emit-c"), ("driver", "driver-c")):
            report[unit] = measure(compilers, mode, Path("src", unit + ".arn"))
        for name, body, code in (("unknown", "TALK TO THE HAND missing", b"E007"),
                                 ("type", "STAY HERE x: int = NEGATIVE", b"E010")):
            source = base / (name + ".arn")
            source.write_text("IT'S SHOWTIME\n    " + body + "\n")
            report[name] = measure(compilers, "emit-c", source, code)
        Path("build/self-profile.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
