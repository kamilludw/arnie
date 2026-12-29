"""Check direct reads, nested updates and escaping values on both task paths."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile


tables = """WHAT'S IN THIS ROW
    COUNTS: {string: int}
    KEYS: {string}

LEARN IT WELL READ(ROWS: [ROW], KEY: string) int
    STAY HERE N = ROWS[0].COUNTS[KEY]
    WHAT IF THIS IS A DREAM N != NO CHANCE && set.contains(ROWS[0].KEYS, KEY)
        TAKE IT BACK N + map.length(ROWS[0].COUNTS) + set.length(ROWS[0].KEYS)
    TAKE IT BACK -1

IT'S SHOWTIME
    STAY HERE ROWS = [ROW(COUNTS = {"a": 40}, KEYS = {"a"})]
    HE HAD TO SPLIT
        STAY HERE A = READ(ROWS, "a")
        STAY HERE B = READ(ROWS, "b")
    TALK TO THE HAND A
    TALK TO THE HAND B
"""


def emit(source):
    path.write_text(source)
    formatted = subprocess.check_output([driver, "fmt", path, "--stdout"])
    path.write_bytes(formatted)
    subprocess.run([driver, "fmt", path, "--check"], check=True)
    code = subprocess.check_output([driver, "emit-c", path], text=True)
    assert code == subprocess.check_output([driver, "emit-c", path], text=True)
    return code


def check(code, expected):
    for mode in ("thread", "inline"):
        flags = [] if mode == "thread" else ["-DARNIE_DETERMINISTIC", "-DARNIE_ARC_STATS"]
        subprocess.run(["cc", "-std=c17", "-O1", "-pthread", *flags, "-fsanitize=address,undefined",
                        "-fno-sanitize-recover=all", "-x", "c", "-", "-o", binary],
                       text=True, input=code, check=True)
        result = subprocess.run([binary], env=dict(os.environ, ARNIE_TASK_TRACE="1"),
                                timeout=20, capture_output=True, text=True, check=True)
        assert result.stdout == expected, result
        assert result.stderr.count(f" call {mode}\n") == 2, result
        if mode == "inline":
            assert " live=0 live_bytes=0 " in result.stderr, result


with tempfile.TemporaryDirectory() as directory:
    driver = Path(sys.argv[1]).resolve()
    path = Path(directory) / "main.arn"
    binary = path.with_suffix("")
    code = emit(tables)
    check(code, "42\n-1\n")
    body = code.split("restart: ;", 1)[1].split("\n}", 1)[0]
    assert "map_get(" in body, body
    assert "arcMap(" not in body, body
