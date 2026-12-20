"""Template grammar, typed slots, compiler diagnostics and native ownership."""
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
source = r'''DO IT LEARN IT WELL MARK(S: string) string
    TALK TO THE HAND S
    TAKE IT BACK string.concat(S, "")

IT'S SHOWTIME
    STAY HERE OUT = string . html ( MARK("<p title=\"%s\">%d%% %s</p>"), [MARK("'"), MARK("&lt;")], [7] )
    WHAT IF THIS IS A DREAM OUT != NO CHANCE
        TALK TO THE HAND OUT
'''
expected = ['<p title="%s">%d%% %s</p>', "'", "&lt;", '<p title="&#39;">7% &amp;lt;</p>']
for bad in ["<p>%s", "<a>%s</p>", "<p title=%s>x</p>", "<a href='//evil/?q=%s'>x</a>",
            "<a href='/q?x=%s%s'>x</a>", "<p style='%s'>x</p>", "<%s></p>", "<!--%s-->",
            "<a href='/x?q=%s' href='/x?q=%d'>x</a>", "<p title='%s", "%s%", "%s%d",
            "<p>" * 33 + "%s" + "</p>" * 33]:
    # Every bad form should fail even if its string slots are supplied.
    strings = ", ".join(['"x"'] * bad.count("%s"))
    ints = "1" if "%d" in bad and bad != "%s%d" else ""
    source += f'    TALK TO THE HAND string.html("{bad}", [{strings}], [{ints}]) == NO CHANCE\n'
    expected.append("AFFIRMATIVE")
for size in (32, 33):
    form = "<span>" * size + "</span>" * size
    source += f'    TALK TO THE HAND string.html("{form}", [], []) != NO CHANCE\n'
    expected.append("AFFIRMATIVE" if size == 32 else "NEGATIVE")

for size in (256, 257):
    source += f'    TALK TO THE HAND string.html("{"%%" * size}", [], []) != NO CHANCE\n'
    expected.append("AFFIRMATIVE" if size == 256 else "NEGATIVE")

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
    for expr, diagnostic in [('string.html(1, [], [])', 'E010'), ('string.html("x", [])', 'E021'),
                             ('string.html("%s", [1], [])', 'E010'),
                             ('string.html("%d", [], ["bad"])', 'E010')]:
        path.write_text("IT'S SHOWTIME\n    STAY HERE _ = " + expr + "\n")
        p = subprocess.run([compiler, "check", path], text=True, capture_output=True)
        assert p.returncode == 1 and diagnostic in p.stderr, p
