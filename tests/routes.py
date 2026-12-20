"""Check routing independently of the loopback server."""
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
source = '''DO IT LEARN IT WELL MARK(S: string) string
    TALK TO THE HAND S
    TAKE IT BACK string.concat(S, "")

IT'S SHOWTIME
    STAY HERE R = string . route ( MARK("/x"), [MARK("/:string"), MARK("/x")] )
    TALK TO THE HAND R[0]
'''
expected = ["/x", "/:string", "/x", "/x"]
for target, rules, want in [
    ("/", ["/"], "/"),
    ("/a/b", ["/:string/b", "/a/:string"], "/a/:string|b"),
    ("/a/c", ["/a/b", "/:string/c"], "/:string/c|a"),
    ("/42", ["/:int", "/:string"], "/:int|42"),
    ("/-9223372036854775808", ["/:int"], "/:int|-9223372036854775808"),
    ("/9223372036854775808", ["/:int", "/:string"], "/:string|9223372036854775808"),
    ("/a+b%252F%C3%A9?x=/", ["/:string"], "/:string|a+b%2Fé"),
    ("/no", ["/:int"], ""), ("/", ["/:string"], ""), ("/x", [], ""),
    ("/x", ["/x", "/y", "/y"], None), ("/", ["/", "/:bad"], None),
    ("/%ff", ["/:string"], None), ("/bad%2", ["/bad"], None),
    ("//x", ["/x"], None), ("/x#y", ["/x"], None), ("x", ["/x"], None),
    ("/a/", ["/a"], None), ("/a//b", ["/a/b"], None),
    ("/" + "a"*4095, ["/:string"], "/:string|" + "a"*4095),
    ("/" + "a"*4096, ["/:string"], None),
    ("/x", ["/r"+str(i) for i in range(129)], None),
    ("/a"*33, ["/:string"], None),
]:
    table = ", ".join(f'"{r}"' for r in rules)
    expr = f'string.route("{target}", [{table}])'
    source += f'    TALK TO THE HAND list.length({expr})\n'
    expected.append(str(0 if want is None else 1 + want.count("|")))
    if want is not None:
        source += f'    TALK TO THE HAND string.join({expr}, "|")\n'
        expected.append(want)

with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / "main.arn"
    path.write_text(source)
    def invoke(*args):
        return subprocess.check_output([compiler, args[0], path, *args[1:]], text=True)

    path.write_text(invoke("fmt", "--stdout"))
    assert invoke("fmt", "--stdout") == path.read_text()
    c = path.with_suffix(".c")
    c.write_text(invoke("emit-c"))
    exe = path.with_suffix("")
    subprocess.run(["cc", "-std=c17", "-fsanitize=address,undefined", "-DARNIE_ARC_STATS",
                    c, "-o", exe], check=True)
    p = subprocess.run([exe], check=True, text=True, capture_output=True)
    assert p.stdout.splitlines() == expected, p
    assert " live=0 live_bytes=0 " in p.stderr and len(p.stderr.splitlines()) == 1, p
    for expr, code in [('string.route(1, [])', 'E010'), ('string.route("/", [1])', 'E010'),
                       ('string.route("/")', 'E021'), ('string.route("/", )', 'E021')]:
        path.write_text("IT'S SHOWTIME\n    STAY HERE _ = " + expr + "\n")
        p = subprocess.run([compiler, "check", path], text=True, capture_output=True)
        assert p.returncode == 1 and code in p.stderr, p

    example = Path("examples/network/routing.arn")
    expected_output = Path("tests/output/routing.txt").read_text()
    assert subprocess.check_output([compiler, "run", example], text=True) == expected_output
    # Route the server's raw request target through the same typed example.
    server = Path("examples/network/server.arn").read_text()
    server = server.replace("/health", "/users/0042/a%2Fb?q")
    server = server.replace('    TAKE IT BACK bytes.encode(PATH)', '''    STAY HERE BODY = DISPATCH(PATH)
    TALK TO THE HAND BODY
    TAKE IT BACK bytes.encode(BODY)''')
    path.write_text(example.read_text().split("IT'S SHOWTIME")[0] + server)
    assert invoke("run") == "outer(inner(42:a/b))\nAFFIRMATIVE\n"
