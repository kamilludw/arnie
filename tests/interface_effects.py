"""Check method effects against the static receiver type on both native drivers."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
source = """\
TRUST ME LABEL
    DO IT LEARN IT WELL READ(SUFFIX: string) string

WHAT'S IN THIS TAG
    TEXT: string

YOU ARE JOHN CONNOR LABEL for TAG
    LEARN IT WELL READ(END: string) string
        TAKE IT BACK string.concat(self.TEXT, END)

LEARN IT WELL DIRECT(T: TAG) string
    TAKE IT BACK string.concat(T.READ("1"), LABEL.READ(T, "2"))

DO IT LEARN IT WELL DYNAMIC(T: LABEL) string
    TAKE IT BACK T.READ("3")

DO IT LEARN IT WELL MAKE() LABEL
    TALK TO THE HAND "receiver"
    TAKE IT BACK TAG(TEXT = string.concat("a", "b"))

DO IT LEARN IT WELL ARG() string
    TALK TO THE HAND "argument"
    TAKE IT BACK "4"

IT'S SHOWTIME
    STAY HERE T = TAG(TEXT = "x")
    TALK TO THE HAND DIRECT(T)
    TALK TO THE HAND DYNAMIC(T)
    TALK TO THE HAND LABEL.READ(MAKE(), ARG())
"""
expected = b"x1x2\nx3\nreceiver\nargument\nab4\n"


def run(command, *args):
    result = subprocess.run([compiler, command, path, *args], capture_output=True, timeout=30)
    assert result.returncode == 0 and not result.stderr, result
    return result.stdout


def reject(program, code, line, token):
    path.write_text(program)
    result = subprocess.run([compiler, "--strict-names", "check", path, "--json"], capture_output=True, timeout=30)
    assert result.returncode == 1 and not result.stdout, result
    error = json.loads(result.stderr)
    assert (error["code"], error["line"]) == (code, line), error
    assert program.encode()[error["start"]:error["end"]] == token.encode(), error
    if code == "E017" and token == "READ":
        assert error["message"] == "method signature mismatch", error
        requirement, = error["related"]
        assert requirement["line"] == 2, error


with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "main.arn"
    reject(source.replace("READ(END", "read(END"), "E004", 8, "read")
    reject(source.replace("READ(END", "READEND"), "E017", 8, "")
    marked = source.replace("    LEARN IT WELL READ", "    DO IT LEARN IT WELL READ")
    reject(marked.replace("DO IT ", "", 1).replace("        TAKE IT BACK",
           "        TALK TO THE HAND END\n        TAKE IT BACK", 1), "E017", 8, "READ")
    reject(marked.replace("LEARN IT WELL DIRECT", "DO IT LEARN IT WELL DIRECT"),
           "E023", 8, "READ")
    for mismatch in ("READ()", "READ(END: int)", "READ(END: string, N: int)"):
        reject(source.replace("READ(END: string)", mismatch), "E017", 8, "READ")
    reject(source.replace("READ(END: string) string", "READ(END: string) int"), "E017", 8, "READ")

    # Even with only a pure implementation, an interface receiver requires DO IT.
    pure = source.replace("DO IT LEARN IT WELL DYNAMIC", "LEARN IT WELL DYNAMIC")
    reject(pure, "E018", 15, "READ(")
    reject(pure.replace('T.READ("3")', 'LABEL.READ(T, "3")'), "E018", 15, "READ(T, ")
    reject(source.replace("LEARN IT WELL DIRECT", "DO IT LEARN IT WELL DIRECT"),
           "E023", 11, "DIRECT")
    reject(source.replace("        TAKE IT BACK", "        TALK TO THE HAND END\n        TAKE IT BACK", 1),
           "E018", 9, "TALK TO THE HAND")

    reject(source.replace("self.TEXT", "UNKNOWN"), "E007", 9, "UNKNOWN")
    reject(source.replace("        TAKE IT BACK", '        STAY HERE PATH, ERR = ioRel("a", "a")\n        TAKE IT BACK', 1),
           "E020", 9, "ERR")

    path.write_text(source.replace("END: string", "END:string"))
    assert run("fmt", "--stdout") == source.encode()
    run("fmt")
    run("fmt", "--check")
    assert path.read_text() == source
    assert run("run") == expected

    # Both concrete and dynamic calls return owned strings. Evaluate MAKE before ARG once.
    c = path.with_suffix(".c")
    c.write_bytes(run("emit-c"))
    exe = path.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "-DARNIE_ARC_STATS", c, "-o", exe], check=True, timeout=30)
    child = subprocess.run([exe], capture_output=True, check=True, timeout=30)
    assert child.stdout == expected and b"live=0 live_bytes=0" in child.stderr, child
