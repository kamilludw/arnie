"""Verify ownership on nested calls, loop exits and deliberately broken graphs."""
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as d:
    file = Path(d) / "test.arn"
    def run(command, ok=True):
        p = subprocess.run([compiler, command, file], capture_output=True, text=True)
        if ok:
            assert p.returncode == 0 and not p.stderr, p
        else:
            assert p.returncode == 1 and p.stderr and not p.stdout, p
        return p.stdout

    file.write_text('''LEARN IT WELL echo(x: string) string
    TAKE IT BACK x

IT'S SHOWTIME
    LIQUID METAL i = 0
    REPEAT i < 3
        STAY HERE x = string.concat(echo("one"), echo("two"))
        i += 1
        WHAT IF THIS IS A DREAM i == 1 || (i == 2 && x == "")
            GO ON
        TALK TO THE HAND x
        ABORT MISSION
''')
    dump = run("ir")
    assert dump.index('"one"') < dump.index("call echo") < dump.index('"two"') < dump.rindex("call echo") < dump.index("call string.concat")
    assert dump.count("release x string") == 3 and dump.count("branch ") == 4, dump
    assert run("run") == "onetwo\n"
    file.write_text("IT'S SHOWTIME\n    TALK TO THE HAND 1 + NEGATIVE\n")
    run("ir", False)
    file.write_text("IT'S SHOWTIME\n    TALK TO THE HAND (\n")
    run("ir", False)

    # Exercise the real verifier directly without exposing a second CLI parser.
    file.write_text(Path("src/syntax/verify.arn").read_text() + """
IT'S SHOWTIME
    STAY HERE entry = label(0)
    STAY HERE done = instruction("return", "void", "", "")
    STAY HERE push = instruction("const", "1", "", " int")
    STAY HERE owner = instruction("param", "s", "", " string")
    STAY HERE drop = instruction("release", "s", " string", "")
    TALK TO THE HAND verified([entry, owner, drop, done], "", " string")
    TALK TO THE HAND verified([entry, owner, done], "", " string")
    TALK TO THE HAND verified([entry, owner, drop, drop, done], "", " string")
    TALK TO THE HAND verified([entry, edge("jump", 7, 7)], "", "")
    TALK TO THE HAND verified([entry, push, edge("branch", 1, 1), label(1), done], "", "")
    TALK TO THE HAND verified([entry, push, edge("jump", 0, 0)], "", "")
    TALK TO THE HAND verified([entry, done, done], "", "")
""")
    assert run("run") == "AFFIRMATIVE\n" + "NEGATIVE\n" * 6
    file.write_text(Path("src/syntax/verify.arn").read_text() + """
IT'S SHOWTIME
    STAY HERE entry = label(0)
    STAY HERE done = instruction("return", "void", "", "")
    STAY HERE push = instruction("const", "1", "", " int")
    STAY HERE fake = instruction("binary", "+", " int", "")
    TALK TO THE HAND verified([entry, push, fake, done], "", "")
    TALK TO THE HAND verified([entry, instruction("return", "string", "", ""), done], "", "")
    TALK TO THE HAND verified([entry, instruction("return", "string", "", "")], "", "")
    TALK TO THE HAND verified([entry, instruction("retain", "x", "", " string"), done], "", "")
""")
    assert run("run") == "NEGATIVE\n" * 4
    file.write_text("""IT'S SHOWTIME
    LIQUID METAL x = string.concat("x", "y")
    x = string.concat(x, "z")
    TALK TO THE HAND x
""")
    dump = run("ir")
    assert dump.index("retain x string") < dump.index("release-old x string") < dump.index("store x string"), dump
