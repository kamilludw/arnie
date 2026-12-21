"""Compare two checked applications using Arnie's fixed benchmark schedule."""
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys
import tempfile


def run(*args):
    p = subprocess.run(args, capture_output=True, text=True, timeout=120, check=True)
    if p.stderr:
        raise RuntimeError(p.stderr)
    return p.stdout


def cases():
    # Split a pair and a zero run across chunks. Use different error positions.
    yield "sales", "129", "903", 114
    yield "sales", "", "", 0
    yield "sales", "1", "", -1
    yield "sales", "/", "0", -1
    yield "sales", "10", "0:", -1
    yield "sales", "99" * 4096, "00", -1
    yield "outage", "100", "001", 4
    yield "outage", "", "", 0
    yield "outage", "01", "2", -1
    yield "outage", "0" * 8192, "0", -1
    yield "outage", "0" * 4096, "0" * 4096, 8192


def measure(compiler, programs, folder, name, left, right, expected):
    source = folder / "case.arn"
    body = Path("examples/reference.arn").read_text().split("LET'S KICK SOME ICE", 1)[0]
    source.write_text(body + f"""LET'S KICK SOME ICE "{name}"
    TAKE IT BACK {name.upper()}("{left}", "{right}")
""")
    result = {}
    for lang, program in programs.items():
        checksum, allocations, *samples = map(int, run(program, name, left, right).split())
        result[lang] = dict(checksum=checksum, allocations=allocations, samples_ns=samples)
    row, = json.loads(run(compiler, "bench", source, "--json"))["benchmarks"]
    if (row["warmups"], row["operations_per_sample"], row["operations"]) != (2, 64, 576):
        raise ValueError("benchmark schedule changed")
    result["arnie"] = row
    for lang, data in result.items():
        if data["checksum"] != expected:
            raise ValueError((name, lang, expected, data))
        if len(data["samples_ns"]) != 9 or min(data["samples_ns"]) < 0:
            raise ValueError((lang, data))
        if lang != "go" and data["allocations"] != 576:
            raise ValueError((lang, data))
    return result


def main(compiler, output):
    flags = ["cc", "-target", "arm64-apple-macos15.0", "-std=c17", "-O2"]
    commands = {
        "c": flags + ["tools/reference/main.c"],
        "go": ["go", "build", "tools/reference/main.go"],
        "arnie": [compiler, "bench", "case.arn", "--json"],
    }
    report = dict(commands=commands, arnie_native=flags, host=platform.platform(),
                  cc=run("cc", "--version").splitlines()[0], go=run("go", "version").strip(),
                  version=Path("VERSION").read_text().strip(),
                  compiler_sha256=hashlib.sha256(Path(compiler).read_bytes()).hexdigest(),
                  go_flags=run("go", "env", "GOFLAGS").strip(), results={}, inputs={})
    with tempfile.TemporaryDirectory() as directory:
        folder = Path(directory)
        programs = {key: folder / key for key in ("c", "go")}
        for lang, program in programs.items():
            run(*commands[lang][:-1], "-o", program, commands[lang][-1])
        for case in cases():
            measure(compiler, programs, folder, *case)
        for name, pattern, expected in (("sales", "12990300", 114 * 1024),
                                        ("outage", "00100001", 4)):
            text = pattern * 1024
            chunks = [text[:4093], text[4093:]]
            report["inputs"][name] = chunks
            report["results"][name] = measure(compiler, programs, folder, name, *chunks, expected)
    Path(output).write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
