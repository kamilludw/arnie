"""Exercise project checking with no driverCheck or code generation."""
import subprocess
import sys
import tempfile
from pathlib import Path

compiler = sys.argv[1]


def compare(path, valid, driver=False):
    def run(action):
        return subprocess.run([compiler, action, path], capture_output=True, timeout=40)

    ref = run("driver-c" if driver else "check")
    assert ref.returncode == int(not valid), ref
    action = "check-driver" if driver else "check-arnie"
    actual = run(action)
    assert actual.returncode == ref.returncode and not actual.stdout, actual
    if valid:
        assert not actual.stderr
    else:
        assert actual.stderr and run(action).stderr == actual.stderr, actual


with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    path = root / "main.arn"
    for body in [
        "STAY HERE unused = 42",
        "STAY HERE x: int = NEGATIVE\n    TALK TO THE HAND x",
        "STAY HERE data, err = ioRead(\"x\")\n    TALK TO THE HAND data",
        "TALK TO THE HAND missing",
        "TALK TO THE HAND list.length(1)",
        "TALK TO THE HAND [1, NEGATIVE][0]",
        "TALK TO THE HAND 1 +",
        "STAY HERE x = 1\n    x += 2\n    TALK TO THE HAND x",
    ]:
        path.write_text("IT'S SHOWTIME\n    " + body + "\n")
        compare(path, False)
    for body in ["TALK TO THE HAND 1\n    TAKE IT BACK 1", "TAKE IT BACK f()"]:
        marker = "DO IT " if body.startswith("TAKE") else ""
        path.write_text(marker + "LEARN IT WELL f() int\n    " + body +
                        "\nIT'S SHOWTIME\n    TALK TO THE HAND f()\n")
        compare(path, False)
    (root / "helper.arn").write_text("LEARN IT WELL f(n: int) int\n    TAKE IT BACK n\n")
    for value, valid in [("1", True), ("NEGATIVE", False)]:
        path.write_text("IT'S SHOWTIME\n    TALK TO THE HAND f(" + value + ")\n")
        compare(root, valid)

for example in sorted(Path("examples").glob("*.arn")):
    compare(example, True)
compare("src/driver.arn", True, True)
compare("src/scanner.arn", True)

with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    path = root / "main.arn"
    dependency = root / "util"
    dependency.mkdir()
    lib = dependency / "lib.arn"
    path.write_text("I HAVE DETAILED FILES util\nIT'S SHOWTIME\n    TALK TO THE HAND util.answer()\n")
    good = "## Answer.\nTURN IT ON LEARN IT WELL answer() int\n    TAKE IT BACK 42\n"
    for source, phrase in [(good[11:], b"documentation"),
                           ("I HAVE DETAILED FILES util\n" + good, b"cycle")]:
        lib.write_text(source)
        compare(path, False)
        diagnostic = subprocess.run([compiler, "check-arnie", path], capture_output=True).stderr
        assert b"at byte" in diagnostic and phrase in diagnostic, diagnostic

    for source in [
        "WHAT'S IN THIS Box\n    item: Box?\n",
        "WHAT'S IN THIS Box\n    item: int\n    item: int\n",
        "WHAT THE HELL ARE YOU Flag\n    Yes\n    Yes\n",
        "WHAT'S IN THIS Box\n    item: int\nTRUST ME Read\n    LEARN IT WELL get() int\n"
        "YOU ARE JOHN CONNOR Read for Box\n    LEARN IT WELL get() bool\n        TAKE IT BACK NEGATIVE\n",
    ]:
        path.write_text(source + "IT'S SHOWTIME\n    TALK TO THE HAND 1\n")
        compare(path, False)
    path.write_text("""WHAT THE HELL ARE YOU Err
    Bad
LEARN IT WELL fetch() (int, Err?)
    TAKE IT BACK 1, NO CHANCE
IT'S SHOWTIME
    LIQUID METAL x, e = fetch()
    WHAT IF THIS IS A DREAM e != NO CHANCE
        e = NO CHANCE
    WHAT IF THIS IS A DREAM e == NO CHANCE
        TALK TO THE HAND x
""")
    compare(path, False)
    for expression, code in [("9223372036854775807 + 1", b"E011"),
                             ("-9223372036854775808 / -1", b"E011"),
                             ("3 % 0", b"E012")]:
        path.write_text("IT'S SHOWTIME\n    TALK TO THE HAND " + expression + "\n")
        compare(path, False)
        assert code in subprocess.run([compiler, "check-arnie", path], capture_output=True).stderr
    for fields in ["    item: Box", "    item: [Other]\nWHAT'S IN THIS Other\n    back: Box"]:
        path.write_text("WHAT'S IN THIS Box\n" + fields + "\nIT'S SHOWTIME\n    TALK TO THE HAND 1\n")
        compare(path, False)
        assert b"E017" in subprocess.run([compiler, "check-arnie", path], capture_output=True).stderr

    for expr in ["[[1]]", "9223372036854775808", '"{bytes.encode("x")}"']:
        path.write_text("IT'S SHOWTIME\n    STAY HERE _ = " + expr + "\n")
        compare(path, False)
    for variant in ["bad", "Bad(Flag)"]:
        path.write_text("WHAT THE HELL ARE YOU Flag\n    " + variant +
                        "\nIT'S SHOWTIME\n    TALK TO THE HAND 1\n")
        compare(path, False)
    for suite in ["interfaces", "lists"]:
        source = Path("tests", suite + ".sh").read_text().split("<<'ARN'\n")[3].split("\nARN\n")[0]
        path.write_text(source + "\n")
        compare(path, True)
        formatted = subprocess.check_output([compiler, "fmt", path, "--stdout"])
        path.write_bytes(formatted)
        compare(path, True)
        assert formatted == subprocess.check_output([compiler, "fmt", path, "--stdout"])
