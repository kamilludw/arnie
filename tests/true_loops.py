"""Return flow, generated control flow and coverage for literal true loops."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()


def run(command, *options, status=0):
    result = subprocess.run([compiler, command, path, *options], capture_output=True, timeout=30)
    assert result.returncode == status, result
    if not status:
        assert not result.stderr, result
    return result


def reject(source, code, line, token):
    path.write_text(source)
    result = run("check", "--json", status=1)
    assert not result.stdout
    error = json.loads(result.stderr)
    assert (error["code"], error["line"]) == (code, line), error
    assert source.encode()[error["start"]:error["end"]] == token.encode(), error


header = "LEARN IT WELL PICK(FLAG: bool) int\n"
body = """        WHAT IF THIS IS A DREAM FLAG
            ABORT MISSION
        TAKE IT BACK 42
"""
loop = header + "    REPEAT AFFIRMATIVE  # test the entire header\n" + body
fallback = "    TAKE IT BACK 7\n"
entry = """
IT'S SHOWTIME
    TALK TO THE HAND PICK(NEGATIVE)
    TALK TO THE HAND PICK(AFFIRMATIVE)
"""

with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "main.arn"
    reject(loop + entry, "E022", 1, "PICK")
    for condition in ("FLAG", "NEGATIVE", "AFFIRMATIVE && FLAG", "AFFIRMATIVE == FLAG"):
        source = header + f"    REPEAT {condition}\n        TAKE IT BACK 42\n" + entry
        if condition == "NEGATIVE":
            source = source.replace("FLAG: bool", "_: bool")
        reject(source, "E022", 1, "PICK")
    reject(loop.replace("AFFIRMATIVE", "1") + entry, "E010", 2, "1")
    reject(loop.replace("AFFIRMATIVE  # test the entire header", "AFFIRMATIVE &&") + entry, "E004", 2, "")

    prefix = header + "    REPEAT AFFIRMATIVE\n"
    reject(prefix + "        TALK TO THE HAND FLAG\n        TAKE IT BACK 0\n" + entry,
           "E018", 3, "TALK TO THE HAND")
    reject(prefix + '        STAY HERE PATH, ERR = ioRel("a", "a")\n        TAKE IT BACK 0\n' + entry,
           "E020", 3, "ERR")
    reject(prefix + """        STAY HERE INNER = FLAG
        WHAT IF THIS IS A DREAM INNER
            ABORT MISSION
    TAKE IT BACK INNER
""" + entry, "E007", 6, "INNER")

    path.write_text(loop + fallback + entry)
    assert run("run").stdout == b"42\n7\n"
    conditional = (loop + fallback + entry).replace("REPEAT AFFIRMATIVE", "REPEAT AFFIRMATIVE && FLAG")
    path.write_text(conditional)
    assert run("run").stdout == b"7\n7\n"
    assert re.search(rb"if \(!v\d+\) break;", run("emit-c").stdout)

    path.write_text(loop + fallback + entry)
    generated = run("emit-c").stdout.split(b"restart: ;", 1)[1]
    assert b"for (;;) {" in generated and b"goto exit" in generated
    assert b"break;" not in generated, generated

    returning = loop.replace("ABORT MISSION", "GO ON")
    reject(returning + fallback + entry, "E015", 6, "TAKE IT BACK 7")
    reject(header + "    REPEAT AFFIRMATIVE\n        GO ON\n        ABORT MISSION\n" + entry,
           "E015", 4, "ABORT MISSION")
    path.write_text(returning + entry.replace("    TALK TO THE HAND PICK(AFFIRMATIVE)\n", ""))
    formatted = run("fmt", "--stdout").stdout
    path.write_bytes(formatted)
    assert run("fmt", "--stdout").stdout == formatted
    assert run("run").stdout == b"42\n"

    path.write_text(returning + """
COME OVER AND FIND OUT "return"
    NO FEAR PICK(NEGATIVE) == 42
""")
    points = json.loads(run("test", "--coverage").stdout)["coverage"]["points"]
    assert [(p["kind"], p["hit"]) for p in points if p["line"] == 2] == [
        ("statement", True), ("true", True), ("false", False)], points
