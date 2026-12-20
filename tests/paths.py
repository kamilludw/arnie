"""Pure lexical paths, guarded results and native ownership."""
from pathlib import Path
import subprocess
import sys
import tempfile


def invoke(command, source, code=None):
    path.write_text(source)
    p = subprocess.run([sys.argv[1], *command.split(), path], capture_output=True, text=True)
    if code:
        assert p.returncode == 1 and code in p.stderr, p
    else:
        assert not p.returncode and not p.stderr, p
    return p.stdout


with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    path = root / "main.arn"
    source = """LEARN IT WELL REL(A: string, B: string) string
    STAY HERE P, ERR = ioRel(A, B)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TAKE IT BACK P
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        WHAT IF THIS IS A DREAM ERR == IoError.Path
            TAKE IT BACK "invalid"
    TAKE IT BACK "unexpected"

DO IT LEARN IT WELL MARK(A: string) string
    TALK TO THE HAND A
    TAKE IT BACK A

IT'S SHOWTIME
    STAY HERE P, ERR = ioRel(MARK("a/b"), MARK("a/bc"))
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND P
    TALK TO THE HAND ioJoin("a//", "../b")
"""
    expected = ["a/b", "a/bc", "../bc", "a//../b"]
    for spelling, clean, base, ext in [
        ("", ".", ".", ""), ("///", "/", "/", ""),
        ("a//b/../", "a", "..", ""), ("file.txt///", "file.txt", "file.txt", ""),
        ("./.env", ".env", ".env", ".env"), ("a.b/x", "a.b/x", "x", ""),
        ("/../x/..", "/", "..", "."), ("a.", "a.", "a.", "."),
        ("../../x/../東京.tar.gz", "../../東京.tar.gz", "東京.tar.gz", ".gz"),
    ]:
        for fn in ["ioClean", "ioBase", "ioExt"]:
            source += f'    TALK TO THE HAND {fn}("{spelling}")\n'
        expected.extend([clean, base, ext])
    for a, b, result in [
        ("", "", "."), ("a/b/..", "./a", "."), ("/", "/x", "x"),
        ("/a/b", "/", "../.."), ("/a", "b", "invalid"), ("a", "/", "invalid"),
        ("../a", "b", "invalid"), ("../a", "../b", "../b"),
        ("a/b", "../c", "../../../c"), ("a/b", "a/c/./d/", "../c/d"),
    ]:
        source += f'    TALK TO THE HAND REL("{a}", "{b}")\n'
        expected.append(result)
    canonical = invoke("fmt --stdout", source)
    assert invoke("fmt --stdout", canonical) == canonical
    c = invoke("emit-c", canonical)
    subprocess.run(["cc", "-std=c17", "-O1", "-fsanitize=address,undefined",
                    "-fno-sanitize-recover=all", "-DARNIE_ARC_STATS", "-x", "c",
                    "-", "-o", root / "app"], input=c, text=True, check=True)
    p = subprocess.run([root / "app"], capture_output=True, text=True, timeout=10)
    assert p.returncode == 0 and p.stdout.splitlines() == expected, p
    assert "live=0 live_bytes=0" in p.stderr, p
    for line, code in [
        ('STAY HERE _ = ioClean(1)', 'E010'),
        ('STAY HERE _ = ioBase("")', None),
        ('STAY HERE _ = ioExt()', 'E021'),
        ('STAY HERE _, _ = ioRel("", 1)', 'E010'),
        ('STAY HERE _, _ = ioRel("", )', 'E004'),
        ('STAY HERE P, _ = ioRel("", "")', 'E020'),
        ('STAY HERE P, E = ioRel("", "")\n    TALK TO THE HAND P', 'E010'),
    ]:
        invoke("check", "IT'S SHOWTIME\n    " + line + "\n", code)

example = Path("examples/paths/main.arn")
subprocess.run([sys.argv[1], "fmt", example, "--check"], check=True)
assert subprocess.check_output([sys.argv[1], "run", example]) == Path("tests/output/paths.txt").read_bytes()
