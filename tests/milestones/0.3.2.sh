#!/bin/sh
set -u
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
python3 - "$1" "$tmp/case.arn" <<'PY'
import json, pathlib, subprocess, sys

compiler, path = sys.argv[1:]
entry = "IT'S SHOWTIME\n    "
def run(*args):
    p = subprocess.run([compiler, "check", path, *args], capture_output=True)
    assert p.returncode == 1 and not p.stdout, p
    return p.stderr

def check(source, code, token, declaration=None, types=(None, None)):
    for newline in ("\r\n", "\n"):
        raw = (source+"\n").replace("\n", newline).encode()
        pathlib.Path(path).write_bytes(raw)
        def span(start, token):
            return dict(start=start, end=start+len(token.encode()),
                        line=1+raw.count(b"\n",0,start), column=start-raw.rfind(b"\n",0,start))
        data, human = run("--json"), run()
        assert (data, human) == (run("--json"), run())
        d = json.loads(data)
        assert d["code"] == code and d["file"] == path, d
        if code == "E010" and "start" not in d:
            print("RED: E010 lacks a byte range for the argument after Unicode text", data.decode())
            sys.exit(1)
        assert d["version"] == 2
        for key, value in span(raw.rindex(token.encode()), token).items():
            assert d[key] == value, d
        assert (d["expected"], d["received"]) == types, d
        assert d["related"] == ([span(raw.index(declaration.encode()), declaration)] if declaration else [])
        assert human.decode().startswith(f"{path}:{d['line']}:{d['column']}: {code}: {d['message']}\n")
        assert d["suggestion"] and d["suggestion"] in human.decode()
        for loc in d["related"]:
            assert f"{path}:{loc['line']}:{loc['column']}:" in human.decode()

try:
    check("LEARN IT WELL pick(_: string, count: int) int\n    TAKE IT BACK count\n"+
          entry+'TALK TO THE HAND pick("🌍é", (NEGATIVE)   )', "E010", "(NEGATIVE)", "count", ("int","bool"))
    check(entry+"STAY HERE n = 2\n    STAY HERE n = 3", "E009", "n", "n")
    check(entry+"GO ON", "E016", "GO ON")
    check(entry+"TALK TO THE HAND lost  ", "E007", "lost")
    check(entry+'STAY HERE n: int = "é"', "E010", '"é"', "n", ("int","string"))
    check(entry+'WHAT IF THIS IS A DREAM 12\n        TALK TO THE HAND 5', "E010", "12", None, ("bool","int"))
    check(entry+"STAY HERE x = 2\n    x = 3", "E013", "x", "x")
    check(entry+"STAY HERE unused = 1", "E014", "unused")
except Exception as error:
    print(repr(error), file=sys.stderr)
    sys.exit(2)
PY
