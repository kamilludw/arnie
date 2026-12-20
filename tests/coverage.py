"""Native source coverage, including test isolation and runtime errors."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()


def run(status=0, *flags):
    result = subprocess.run([compiler, "test", file, *(flags or ["--coverage"])],
                            capture_output=True, timeout=30)
    assert result.returncode == status, result
    return result


with tempfile.TemporaryDirectory() as directory:
    file = Path(directory) / 'odd"name.arn'
    file.write_text('COME OVER AND FIND OUT "only"\n    NO FEAR AFFIRMATIVE\n')
    zero = json.loads(run().stdout)["coverage"]
    assert zero["points"] == []
    assert zero["statements"] == zero["branches"] == {"covered": 0, "total": 0}
    assert b"usage:" in run(2, "--coverage", "--json").stderr

    source = """# café
LEARN IT WELL HALF(N: int) int
    WHAT IF THIS IS A DREAM N > 0
        TAKE IT BACK 10 / N
    TAKE IT BACK 1 / N

COME OVER AND FIND OUT "one"
    TALK TO THE HAND "first"
    NO FEAR HALF(1) == 10

COME OVER AND FIND OUT "trap"
    NO FEAR HALF(0) == 0
"""
    data = source.replace("\n", "\r\n").encode()
    file.write_bytes(data)
    failed = run(1)
    assert not failed.stderr and failed.stdout == run(1).stdout
    report = json.loads(failed.stdout)
    coverage = report.pop("coverage")
    assert report == json.loads(run(1, "--json").stdout)
    assert report["tests"][1]["message"] == "division by zero"
    assert len(coverage["points"]) == 5
    for point in coverage["points"]:
        assert point["file"] == str(file) and point["hit"]
        line = data.splitlines()[point["line"] - 1]
        assert point["column"] == len(line) - len(line.lstrip()) + 1
        assert data[point["start"]:point["end"]] == line.lstrip()
    file.write_text(source.replace("N > 0", "1"))
    assert b"bool" in run(1).stderr

    file.write_text("""WHAT THE HELL ARE YOU STATUS
    ON
    OFF

LEARN IT WELL TOTAL(S: STATUS) int
    LIQUID METAL N = 0
    REPEAT ITEM in [1, 2]
        N += ITEM
    REPEAT N < 3
        N += 1
    HOW DO I LOOK S
        ON
            TAKE IT BACK N
        OFF
            TAKE IT BACK 0

COME OVER AND FIND OUT "on"
    NO FEAR TOTAL(STATUS.ON) == 3
""")
    c = json.loads(run().stdout)["coverage"]
    assert [(p["line"], p["kind"], p["hit"]) for p in c["points"] if p["kind"] != "statement"] == [
        (7, "true", True), (7, "false", True), (9, "true", False), (9, "false", True),
        (12, "arm", True), (14, "arm", False)]
    assert c["branches"] == {"covered": 4, "total": 6}

    # The method name and the ordinary function name occupy separate fields.
    file.write_text(Path("examples/interfaces.arn").read_text() + """
COME OVER AND FIND OUT "meter"
    NO FEAR MEASURE(METER(VALUE = 40)) == 42
""")
    points = json.loads(run().stdout)["coverage"]["points"]
    assert [(p["function"], p["hit"]) for p in points] == [("READ", True), ("MEASURE", True)], points
