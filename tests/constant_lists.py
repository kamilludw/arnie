"""Check native constant-list storage, copy-on-write and fallback behavior."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()


def run(*args):
    result = subprocess.run(args, capture_output=True, timeout=60)
    assert not result.returncode and not result.stderr, result
    return result.stdout


def exercise(source, expected, stats=None):
    path.write_text(source)
    path.write_bytes(run(compiler, "fmt", path, "--stdout"))
    run(compiler, "fmt", path, "--check")
    code = run(compiler, "emit-c", path)
    assert code == run(compiler, "emit-c", path)
    unit = path.with_suffix(".c")
    unit.write_bytes(code)
    exe = path.with_suffix("")
    # List counters are separate from string ARC and not atomic in task programs.
    flags = ["-DARNIE_LIST_STATS"] if stats is not None else []
    run("cc", "-std=c17", "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
        "-DARNIE_ARC_STATS", *flags, unit, "-o", exe)
    result = subprocess.run([exe], capture_output=True, text=True, timeout=30)
    assert result.returncode == 0 and result.stdout == expected, result
    assert " live=0 live_bytes=0 " in result.stderr, result
    if stats is not None:
        copied, changes = stats
        assert result.stderr.startswith(
            f"LIST copied_bytes={copied} capacity_changes={changes}\n"), result


with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "main.arn"
    values = """LEARN IT WELL VALUES() [int]
    TAKE IT BACK [8, -4, 2]

"""
    exercise(values + """LEARN IT WELL READ(XS: [int]) int
    TAKE IT BACK XS[1] + VALUES()[2]

IT'S SHOWTIME
    LIQUID METAL XS = VALUES()
    STAY HERE OLD = XS
    HE HAD TO SPLIT
        STAY HERE A = READ(XS)
        STAY HERE B = READ(OLD)
    TALK TO THE HAND A + B
    REPEAT X in XS
        TALK TO THE HAND X
        XS = list.put(XS, 1, 6)
    TALK TO THE HAND XS[1]
    TALK TO THE HAND OLD[1]
    LIQUID METAL MORE = VALUES()
    MORE = list.append(MORE, 17)
    TALK TO THE HAND MORE[3]
    TALK TO THE HAND list.length(VALUES())
    TALK TO THE HAND VALUES()[1..3][0]
""", "-4\n8\n-4\n2\n6\n-4\n17\n3\n-4\n")

    mark = """DO IT LEARN IT WELL MARK(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

"""
    exercise(mark + """DO IT LEARN IT WELL CALLS() [int]
    TAKE IT BACK [1, MARK(2), MARK(3)]

IT'S SHOWTIME
    TALK TO THE HAND CALLS()[1]
    TALK TO THE HAND CALLS()[2]
    TALK TO THE HAND [string.concat("a", "b")][0]
""", "2\n3\n2\n2\n3\n3\nab\n", (0, 5))

    prefix = "IT'S SHOWTIME\n    TALK TO THE HAND [1, "
    for item, code in [("", "E004"), ("-9223372036854775809", "E011"),
                       ("NEGATIVE", "E010"), ("UNKNOWN", "E007")]:
        path.write_text(prefix + item + "][0]\n")
        result = subprocess.run([compiler, "check", path, "--json"], capture_output=True)
        assert result.returncode == 1 and not result.stdout, result
        error = json.loads(result.stderr)
        assert error["code"] == code and error["end"] == len(prefix + item), error

    path.write_text(mark + values.replace("8,", "MARK(8),") +
                    "IT'S SHOWTIME\n    TALK TO THE HAND VALUES()[0]\n")
    error = subprocess.run([compiler, "emit-c", path], capture_output=True)
    assert error.returncode == 1 and b"E018" in error.stderr and not error.stdout, error

    large = ", ".join(map(str, range(64)))
    exercise(f"""DO IT LEARN IT WELL SHOW() int
    STAY HERE EMPTY: [int] = []
    TALK TO THE HAND list.length(EMPTY)
    TALK TO THE HAND [-9223372036854775808, 9223372036854775807][0]
    TALK TO THE HAND [-0.0, 3.5][0]
    TALK TO THE HAND [NEGATIVE][0]
    TAKE IT BACK [{large}][63]

IT'S SHOWTIME
    TALK TO THE HAND SHOW()
""", "0\n-9223372036854775808\n-0\nNEGATIVE\n63\n", (0, 0))

    exercise(values + """LEARN IT WELL QUEUE() [int]
    TAKE IT BACK [2, 1, 5, 3, 0]

IT'S SHOWTIME
    LIQUID METAL XS = VALUES()
    XS = list.put(XS, 0, 55)
    TALK TO THE HAND XS[0]
    TALK TO THE HAND VALUES()[0]
    LIQUID METAL Q = QUEUE()
    Q = priority.pop(Q)
    TALK TO THE HAND priority.length(Q)
    TALK TO THE HAND QUEUE()[1]
""", "55\n8\n0\n1\n", (64, 2))

    exercise(values + """IT'S SHOWTIME
    STAY HERE ORIGINAL = VALUES()
    STAY HERE EXTRA = list.append(ORIGINAL, 9)
    TALK TO THE HAND list.length(ORIGINAL)
    TALK TO THE HAND EXTRA[3]
    TALK TO THE HAND list.length(VALUES())
""", "3\n9\n3\n", (24, 1))
