"""Compare private ABI resolution and error locations with the C driver."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def run(*args, status=0):
    p = subprocess.run(args, capture_output=True)
    assert p.returncode == status, (args, p.stderr)
    if len(args) > 1 and args[1] == "resolve":
        assert b"unknown name driverMark" in p.stderr and p.stdout.startswith(b"file 0 ")
    else:
        assert not (p.stdout if status else p.stderr), (args, p.stdout, p.stderr)
    return p.stderr if status else p.stdout


def compile_driver(body):
    source.write_text(body)
    out = run(compiler, "driver-ir", source)
    assert run(compiler, "driver-ir", source) == out
    source.write_bytes(run(compiler, "fmt-driver", source))
    assert run(compiler, "fmt-driver", source) == source.read_bytes()
    assert run(compiler, "driver-ir", source) == out
    unit = directory / "driver.c"
    unit.write_bytes(out)
    run("cc", "-std=c17", "-include", "src/native.h", unit, host, "-o", program)
    return run(program)


compiler = sys.argv[1]
entry = "IT'S SHOWTIME\n    TALK TO THE HAND "
with tempfile.TemporaryDirectory() as tmp:
    directory = Path(tmp)
    source = directory / "test.arn"
    host = directory / "host.c"
    program = directory / "driver"
    source.write_text(entry + "driverMark(1)\n")
    run(compiler, "driver-c", source)
    for command in ("check", "typecheck", "resolve", "ir", "emit-ir", "emit-c"):
        run(compiler, command, source, status=1)
    plain, indexed = Path("src/native.h").read_text().split("#define DRIVER_INDEXED")
    calls = []
    definitions = []
    for section, arg, param in ((plain, "", "void"), (indexed, "7", "int64_t x")):
        for name in re.findall(r"X\((driver\w+)\)", section):
            calls.append(f"{name}({arg})")
            value = "x + " if arg else ""
            definitions.append(f"int64_t {name}({param}) {{ return {value}{len(calls)}; }}")
    host.write_text("\n".join(definitions) + "\n")
    output = compile_driver(entry + "\n    TALK TO THE HAND ".join(calls) + "\n")
    assert output == "".join(f"{i + (7 if '(7)' in call else 0)}\n"
                             for i, call in enumerate(calls, 1)).encode()
    body = "DO IT LEARN IT WELL mark(x: int) int\n    TAKE IT BACK driverMark(x)\n\n"
    assert compile_driver(body + entry + "mark(7)\n") == output.splitlines(True)[calls.index("driverMark(7)")]
    local = "LEARN IT WELL driverMark() int\n    TAKE IT BACK 9\n\n"
    assert compile_driver(local + entry + "driverMark()\n") == b"9\n"
    pure = body.removeprefix("DO IT ") + entry + "mark(1)"
    for bad, code, token in [(entry + "driverOpen(1)", "E021", "driverOpen"),
                             (entry + "driverMark()", "E021", "driverMark"),
                             (entry + "driverMark(1, 2)", "E021", "driverMark"),
                             (entry + "driverMark(NEGATIVE)", "E010", "NEGATIVE"),
                             (pure, "E018", "driverMark")]:
        source.write_text(bad + "\n")
        reference = run(compiler, "driver-c", source, status=1).decode()
        error = json.loads(run(compiler, "driver-ir", source, status=1))
        offset = bad.index(token)
        line = bad[:offset].count("\n") + 1
        column = offset - bad.rfind("\n", 0, offset)
        assert f":{line}:{column}: {code}:" in reference, reference
        assert error["code"] == code and error["start"] == offset, error
    for bad in ("driverMark(", "driverUnknown(1)", "driverMark(1) + NEGATIVE"):
        source.write_text(entry + bad + "\n")
        run(compiler, "driver-ir", source, status=1)
    source.write_text(entry + 'bytes.at(bytes.encode("*"), 0)\n')
    assert b"unsupported IR body" in run(compiler, "driver-ir", source, status=1)
