"""Native layout, formatting and physical source ranges across continuations."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
single = """LEARN IT WELL ADD(A: int, X: int) int
    TAKE IT BACK A + X

IT'S SHOWTIME
    STAY HERE XS = [1, 2, 3, 4]
    TALK TO THE HAND XS.filter((X: int) bool => X > 2).fold(0, ADD)
    TALK TO THE HAND map.length({"#(": 1, ")": 2})
"""
multi = """LEARN IT WELL ADD(A: int, X: int) int
    TAKE IT BACK A + X

IT'S SHOWTIME
    STAY HERE XS = [
        1, 2,  # ] ignored

        # [ also ignored
        3, 4
    ]
    TALK TO THE HAND XS  # keep the chain
        .filter((X: int) bool => X > 2)
        .fold(
            0, ADD
        )
    TALK TO THE HAND map.length({
            "#(": 1, ")": 2
    })
"""

with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "main.arn"

    def invoke(command, *args, rc=0):
        result = subprocess.run([compiler, command, path, *args], capture_output=True, timeout=15)
        assert result.returncode == rc, result
        assert rc or not result.stderr, result
        return result.stderr if rc else result.stdout

    path.write_text(single)
    expected = invoke("run")
    assert expected == b"7\n2\n"
    # Arbitrary continuation spacing, including dedents, must leave the suite alone.
    raw = multi.replace("        ", " ").replace("1, 2,  #", "1,2,#").replace("    ]", "]")
    path.write_bytes(raw.rstrip().replace("\n", "\r\n").encode())
    assert invoke("run") == expected
    assert invoke("fmt", "--stdout") == multi.encode()
    for _ in range(2):
        invoke("fmt")
        assert path.read_text() == multi
        invoke("fmt", "--check")
    assert invoke("run") == expected

    for newline in ("\n", "\r\n"):
        for token, replacement in (("3, 4", "MISSING, 4"), ("0, ADD", "MISSING, ADD"),
                                   ("map.length", "MISSING + map.length")):
            bad = multi.replace(token, replacement)
            data = bad.replace("\n", newline).encode()
            path.write_bytes(data)
            err = json.loads(invoke("check", "--json", rc=1))
            offset = data.index(b"MISSING")
            assert err["code"] == "E007", err
            assert (err["line"], err["column"], err["start"], err["end"]) == (
                data[:offset].count(b"\n") + 1, offset - data.rfind(b"\n", 0, offset),
                offset, offset + 7), err

    head = "IT'S SHOWTIME\n    TALK TO THE HAND "
    for invalid in ("(\n1", "[\n1)", "{\n1]", "1)", "(\n\t1\n)", "1 +\n    2", '"open\nclose"'):
        path.write_text(head + invalid)
        invoke("check", rc=1)
        invoke("fmt", rc=1)
        assert path.read_text() == head + invalid
    # Enforce the byte limit per physical line, including LF.
    for size in (65536, 65537):
        path.write_text(head + "(\n1 #" + "x" * (size - 4) + "\n)\n")
        if size == 65536:
            assert invoke("run") == b"1\n"
        else:
            assert b"E001" in invoke("check", rc=1)

    order = """DO IT LEARN IT WELL MARK(X: int) int
    TALK TO THE HAND X
    TAKE IT BACK X

IT'S SHOWTIME
    STAY HERE XS = [
        MARK(1),
        MARK(2)
    ]
    TALK TO THE HAND XS[0]
"""
    path.write_text(order)
    assert invoke("run") == b"1\n2\n1\n"
    path.write_text(order.replace("MARK(2)", 'MARK("oops")'))
    err = json.loads(invoke("check", "--json", rc=1))
    assert (err["code"], err["line"], err["column"]) == ("E010", 8, 14), err
    assert err["related"][0]["line"] == 1, err

    # The layout scan must leave interpolation limits to the token formatter.
    path.write_text("IT'S SHOWTIME\n  TALK TO THE HAND " + '"{' * 129 + '0')
    assert b":2:277: E008:" in invoke("fmt", "--stdout", rc=1)
