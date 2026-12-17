"""Exercise module identity, declaration order and diagnostics through verified IR."""
from pathlib import Path
import subprocess
import sys
import tempfile


def run(action, path, error=None, *flags):
    p = subprocess.run([sys.argv[1], action, path, *flags], capture_output=True, timeout=15)
    if error:
        assert p.returncode == 1 and not p.stdout and error in p.stderr, p
    else:
        assert not p.returncode and not p.stderr, p
    return p.stdout


with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    (root / "pkg/lib").mkdir(parents=True)
    (root / "other").mkdir()
    main = root / "main.arn"
    api = root / "pkg/lib/api.arn"
    helper = api.with_name("helper.arn")
    other = root / "other/api.arn"
    main.write_text("""I HAVE DETAILED FILES pkg.lib

I HAVE DETAILED FILES other

IT'S SHOWTIME
    other.show(lib.echo("a"), other.echo("b"))
""")
    helper.write_text("""LEARN IT WELL suffix(s: string) string
    TAKE IT BACK string.concat(s, "!")
""")
    api.write_text("""## Add a suffix.
TURN IT ON LEARN IT WELL echo(s: string) string
    TAKE IT BACK suffix(s)
""")
    other.write_text("""## Echo the argument.
TURN IT ON DO IT LEARN IT WELL echo(s: string) string
    TALK TO THE HAND s
    TAKE IT BACK s

## Print two strings.
TURN IT ON DO IT LEARN IT WELL show(a: string, b: string) void
    TALK TO THE HAND a
    TALK TO THE HAND b
    TAKE IT BACK
""")
    for path in (main, api, helper, other):
        assert run("fmt", path, None, "--stdout") == path.read_bytes(), (path, run("fmt", path, None, "--stdout"))
    for action in ("ir", "ir-opt", "emit-ir"):
        out = run(action, main)
        assert out == run(action, root) == run(action, main)
        if action != "emit-ir":
            assert out.index(b"call pkg/lib.echo") < out.index(b"call other.echo")
            assert out.index(b"function pkg/lib.echo") < out.index(b"function pkg/lib.suffix")
            assert b"call pkg/lib.suffix" in out
            start = api.read_bytes().index(b"echo(")
            assert f"source 1:{start}:{start + 4} pkg/lib\nfunction pkg/lib.echo".encode() in out
    c = root / "out.c"
    c.write_bytes(out)
    subprocess.run(["cc", "-std=c17", "-DARNIE_ARC_STATS", c, "-o", root / "run"], check=True)
    p = subprocess.run([root / "run"], capture_output=True, check=True)
    assert p.stdout == run("run", main) == b"b\na!\nb\n" and b"live=0" in p.stderr, p

    original = main.read_text()
    for old, new, error in [("pkg.lib", "missing", b"cannot open imported module"),
                            ("lib.echo", "lib.suffix", b"E007"),
                            ('"a"', "1", b"E010"),
                            ("lib.echo", "lib.", b"E")]:
        main.write_text(original.replace(old, new))
        run("emit-ir", main, error)
    main.write_text(original)
    helper.write_text(api.read_text())
    run("ir", main, b"E009")
    helper.write_text("I HAVE DETAILED FILES pkg.lib\n")
    run("ir", main, b"import cycle")
    helper.write_text('LEARN IT WELL suffix(s: string) string\n    TAKE IT BACK "{s}"\n')
    assert b"build_string(((Part[])" in run("emit-ir", main)
    helper.write_text('LEARN IT WELL suffix(s: string) string\n    TAKE IT BACK "{s}{float.fromInt(1)}"\n')
    c.write_bytes(run("emit-ir", main))
    subprocess.run(["cc", "-std=c17", c, "-o", root / "run"], check=True)
    assert subprocess.check_output([root / "run"]) == run("run", main) == b"b\na1\nb\n"
    # A left-associated chain exceeds the verified expression depth limit.
    helper.write_text('LEARN IT WELL suffix(s: string) string\n    STAY HERE n = '
                      + ' + '.join(['1'] * 140) + '\n    TAKE IT BACK "{s}{n}"\n')
    assert run("run", main) == b"b\na140\nb\n"
    run("emit-ir", main, b"helper.arn at byte 0: unsupported IR body")
    helper.write_text("LEARN IT WELL suffix(s: string) string\n    TAKE IT BACK s\n")
    for i in range(124):
        (root / f"part{i}.arn").touch()
    assert b"call pkg/lib.echo" in run("ir", root)
    (root / "extra.arn").touch()
    run("ir", root, b"exceeds 128 files")
