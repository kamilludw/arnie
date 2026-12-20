"""Resolution vectors from RFC 3986 section 5.4 plus codec and ownership checks."""
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
base = "http://a/b/c/d;p?q"
vectors = {
    "g:h": "g:h", "g": "http://a/b/c/g", "./g": "http://a/b/c/g",
    "g/": "http://a/b/c/g/", "/g": "http://a/g", "//g": "http://g",
    "?y": "http://a/b/c/d;p?y", "g?y": "http://a/b/c/g?y", "#s": base + "#s",
    "g?y#s": "http://a/b/c/g?y#s", ";x": "http://a/b/c/;x", "": base,
    ".": "http://a/b/c/", "..": "http://a/b/", "../g": "http://a/b/g",
    "../../g": "http://a/g", "../../../../g": "http://a/g", "/./g": "http://a/g",
    "/../g": "http://a/g", "g.": "http://a/b/c/g.", "g/./h": "http://a/b/c/g/h",
    "g/../h": "http://a/b/c/h", "g?y/../x": "http://a/b/c/g?y/../x",
    "http:g": "http:g", "?#": "http://a/b/c/d;p?#", "%2E%2E//": "http://a/b/c/%2E%2E//",
}
source = '''DO IT LEARN IT WELL MARK(S: string) string
    TALK TO THE HAND S
    TAKE IT BACK string.concat(S, "")

LEARN IT WELL RESOLVE(B: string, R: string) string
    STAY HERE U = string . urlResolve ( B, R )
    WHAT IF THIS IS A DREAM U != NO CHANCE
        TAKE IT BACK U
    TAKE IT BACK "invalid"

IT'S SHOWTIME
    TALK TO THE HAND RESOLVE(MARK("https://host"), MARK("a"))
    TALK TO THE HAND RESOLVE("relative", "g")
    TALK TO THE HAND RESOLVE("http://a", "%xy")
    TALK TO THE HAND string.queryDecode("%") == NO CHANCE
    TALK TO THE HAND string.queryDecode("%C0%80") == NO CHANCE
    STAY HERE S = string.queryDecode("a+%2b~")
    WHAT IF THIS IS A DREAM S != NO CHANCE
        TALK TO THE HAND S
'''
expected = ["https://host", "a", "https://host/a", "invalid", "invalid",
            "AFFIRMATIVE", "AFFIRMATIVE", "a++~"]
for ref, result in vectors.items():
    source += f'    TALK TO THE HAND RESOLVE("{base}", "{ref}")\n'
    expected.append(result)
for bad in ["a b", "3:x", "a#b#c", "x://host:abc", "x://[oops", "//a@b@c", "é"]:
    source += f'    TALK TO THE HAND list.length(string.urlParse("{bad}"))\n'
    expected.append("0")

with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "main.arn"
    path.write_text(source)
    def invoke(*args):
        return subprocess.run([compiler, args[0], path, *args[1:]], text=True, capture_output=True, check=True).stdout

    path.write_text(invoke("fmt", "--stdout"))
    assert invoke("fmt", "--stdout") == path.read_text()
    c = Path(d) / "main.c"
    c.write_text(invoke("emit-c"))
    exe = Path(d) / "main"
    subprocess.run(["cc", "-std=c17", "-fsanitize=address,undefined", "-DARNIE_ARC_STATS",
                    c, "-o", exe], check=True)
    p = subprocess.run([exe], check=True, text=True, capture_output=True)
    assert p.stdout.splitlines() == expected, p
    assert " live=0 live_bytes=0 " in p.stderr and len(p.stderr.splitlines()) == 1, p
    for expr, diagnostic in [('string.urlParse(1)', 'E010'), ('string.urlResolve("a")', 'E021')]:
        path.write_text("IT'S SHOWTIME\n    STAY HERE _ = " + expr + "\n")
        p = subprocess.run([compiler, "check", path], text=True, capture_output=True)
        assert p.returncode == 1 and diagnostic in p.stderr, p
