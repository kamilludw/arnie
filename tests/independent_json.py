"""Exercise the optional link, including its smaller language and the public v2 streams."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile


mixed, bootstrap, independent = map(Path, sys.argv[1:])
entry = b"IT'S SHOWTIME\n    "
show = entry + b"TALK TO THE HAND "


def run(compiler, *args, status=0):
    result = subprocess.run([compiler, *args], capture_output=True, timeout=30)
    assert result.returncode == status, (args, result)
    assert not (result.stdout if status else result.stderr), result
    return result.stderr if status else result.stdout


def reject(file, code, start, end):
    raw = run(independent, "check", file, "--json", status=1)
    assert raw.endswith(b"\n") and raw.count(b"\n") == 1, raw
    data = json.loads(raw)
    prefix = file.read_bytes()[:start] if file.is_file() else b""
    assert data["version"] == 2 and data["file"] == str(file), data
    assert (data["code"], data["start"], data["end"]) == (code, start, end), data
    assert data["line"] == prefix.count(b"\n") + 1, data
    assert data["column"] == len(prefix.split(b"\n")[-1]) + 1, data
    assert data["message"] and isinstance(data["related"], list), data
    for field in ("expected", "received", "suggestion"):
        assert data[field] is None or isinstance(data[field], str), data
    return data


for compiler in mixed, bootstrap:
    report = run(compiler, "conformance", "--frozen", independent)
    assert json.loads(report) == {"suite": 1, "cases": 10, "divergences": []}, report

with tempfile.TemporaryDirectory() as tmp:
    file = Path(tmp, 'é"\\\n\t\x01.arn')
    for n in (b"-9223372036854775808", b"9223372036854775807"):
        file.write_bytes(show + n)
        assert run(independent, "check", file, "--json") == b'{"version":2,"errors":[]}\n'
        assert not run(independent, "check", file)
    for code, data, target in [
        ("E001", show + b"\xff", b""),
        ("E002", b"IT'S SHOWTIME\n  TALK TO THE HAND 1\n", b""),
        ("E003", show + b"1;\n", b""),
        ("E003", show + b"\n    STAY HERE BAD =\n", b""),
        ("E007", b"# \xf0\x9f\x9a\x80\r\n" + show.replace(b"\n", b"\r\n") + b'"\xc3\xa9 {MISSING}"', b"MISSING"),
        ("E007", show + b"ioSqlPoolStrict(1, 2)\n", b"ioSqlPoolStrict"),
        ("E010", entry + b"STAY HERE COUNT: int = NEGATIVE\n", b"NEGATIVE"),
        ("E011", show + b"-9223372036854775809\n", b""),
        ("E014", entry + b"STAY HERE COUNT: int = 0\n", b"COUNT"),
    ]:
        file.write_bytes(data)
        points = {"E001": 0, "E002": 14, "E003": 35 if b";" not in data else 36,
                  "E011": len(data.rstrip())}
        start = points.get(code, data.index(target))
        error = reject(file, code, start, start + len(target))
        if code == "E010":
            assert (error["expected"], error["received"]) == ("int", "bool"), error
            assert error["related"] == [dict(line=2, column=15, start=28, end=33)], error
        assert run(independent, "check", file, status=1) == run(mixed, "check-arnie", file, status=1)

    for args in [("check", file, "--stats"), ("check", file, "--json", "--json"),
                 ("build", file, "--json"), ("check-arnie", file, "--json")]:
        assert run(independent, *args, status=2).startswith(b"usage:")
    assert run(independent, "check", Path(tmp, "absent"), "--json", status=2)
    file.write_bytes(b"I HAVE DETAILED FILES lib\n" + show + b"lib.answer()\n")
    reject(file, "E007", 0, 0)
    helper = Path(tmp, "lib", "answer.arn")
    helper.parent.mkdir()
    helper.write_bytes(b"## Answer.\nTURN IT ON LEARN IT WELL answer() int\n    TAKE IT BACK MISSING\n")
    start = helper.read_bytes().index(b"MISSING")
    error = json.loads(run(independent, "check", file, "--json", status=1))
    assert (error["file"], error["code"], error["start"], error["end"]) == (
        str(helper), "E007", start, start + 7), error

    guarded = b"""WHAT THE HELL ARE YOU FAULT
    EMPTY

LEARN IT WELL READ() (int, FAULT?)
    TAKE IT BACK 42, NO CHANCE

IT'S SHOWTIME
    STAY HERE ANSWER, ERR = READ()
"""
    for suffix, code in [(b"    TALK TO THE HAND ANSWER\n", "E010"),
                         (b"", "E020")]:
        file.write_bytes(guarded + suffix)
        native = json.loads(run(mixed, "check", file, "--json", status=1))
        assert native["code"] == code and native["related"], native
        observed = reject(file, code, native["start"], native["end"])
        assert observed["related"] == native["related"], observed

source = Path("examples/distribution/independent_check.arn")
for compiler in mixed, bootstrap, independent:
    assert run(compiler, "check", source, "--json") == b'{"version":2,"errors":[]}\n'
    assert run(compiler, "fmt", source, "--stdout") == source.read_bytes()
    assert run(compiler, "run", source) == Path("tests/output/independent_check.txt").read_bytes()
