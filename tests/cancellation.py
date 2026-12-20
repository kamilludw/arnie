"""Scoped cancellation and child-side fake-clock boundaries."""
import subprocess
import sys
import tempfile
from pathlib import Path

compiler = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as d:
    source = Path(d) / "main.arn"
    entry = "IT'S SHOWTIME\n"
    root = "    STAY HERE H = task.deadline(9)\n"
    for body, code in [
        ("    YOU'RE FIRED H", "E007"),
        ("    STAY HERE H = 1\n    YOU'RE FIRED H", "E010"),
        (root + "    TALK TO THE HAND H", "E010"),
        (root + "    H = 2", "E013"),
        (root + "    TALK TO THE HAND task.snapshot(9)", "E004"),
        (root + "    TALK TO THE HAND task.snapshot(H", "E005"),
        (root.replace("(9)", "(AFFIRMATIVE)"), "E010"),
        (root.replace("STAY HERE", "LIQUID METAL"), "E010"),
        (root + "    STAY HERE X = task.child(H, NEGATIVE)", "E010"),
        ("    WHAT IF THIS IS A DREAM AFFIRMATIVE\n    " + root +
         "        YOU'RE FIRED H\n    YOU'RE FIRED H", "E007"),
    ]:
        source.write_text(entry + body + "\n")
        p = subprocess.run([compiler, "check", source], capture_output=True, text=True)
        assert p.returncode == 1 and code in p.stderr, (body, p)

    for result, code in [
        ("H", "E010"),
        ("APPLY((X: int) int => H + X)", "E010"),
        ("APPLY((X: int) int => task.snapshot(H) + X)", "E007"),
    ]:
        source.write_text(f"""LEARN IT WELL APPLY(F: (int) => int) int
    TAKE IT BACK F(1)

LEARN IT WELL ESCAPE() int
    STAY HERE H = task.deadline(9)
    TAKE IT BACK {result}

IT'S SHOWTIME
    TALK TO THE HAND ESCAPE()
""")
        p = subprocess.run([compiler, "check", source], capture_output=True, text=True)
        assert p.returncode == 1 and code in p.stderr, (result, p)

    source.write_text("""LEARN IT WELL POLL(LIMIT: int) int
    LIQUID METAL NOW = 4
    REPEAT NOW < 7
        WHAT IF THIS IS A DREAM NOW >= LIMIT
            TAKE IT BACK NOW
        NOW += 1
    TAKE IT BACK 7

LEARN IT WELL NEST(LIMIT: int) int
    STAY HERE OUTER = task.deadline(LIMIT)
    STAY HERE INNER = task.child(OUTER, 6)
    HE HAD TO SPLIT
        STAY HERE RESULT = POLL(task.snapshot(INNER))
    TAKE IT BACK RESULT

IT'S SHOWTIME
    LIQUID METAL AT = 5
    STAY HERE ROOT = task.deadline(AT)
    AT = 9
    STAY HERE NEXT = task.child(ROOT, AT)
    STAY HERE FREE = task.deadline(9223372036854775807)
    STAY HERE COPY = task.snapshot(NEXT)
    YOU'RE FIRED ROOT
    YOU'RE FIRED ROOT
    HE HAD TO SPLIT
        STAY HERE A = NEST(COPY)
        STAY HERE B = NEST(task.snapshot(NEXT))
        STAY HERE C = NEST(task.snapshot(FREE))
    TALK TO THE HAND A
    TALK TO THE HAND B
    TALK TO THE HAND C
    TALK TO THE HAND task.snapshot(NEXT)
    TALK TO THE HAND task.snapshot(FREE)
""")
    def run(*args):
        return subprocess.run(args, check=True, capture_output=True, text=True, timeout=30)

    run(compiler, "fmt", source, "--check")
    c = source.with_suffix(".c")
    c.write_text(run(compiler, "emit-c", source).stdout)
    exe = source.with_suffix("")
    run("cc", "-std=c17", "-fsanitize=address,undefined", c, "-o", exe)
    p = run(exe)
    assert not p.stderr and p.stdout == "5\n4\n6\n-9223372036854775808\n9223372036854775807\n", p

    example = Path("examples/tasks/cancellation.arn")
    run(compiler, "fmt", example, "--check")
    p = run(compiler, "run", example)
    assert not p.stderr and p.stdout == Path("tests/output/cancellation.txt").read_text(), p

    source.write_text(entry + '    TALK TO THE HAND "deadline"\n')
    assert "taskSnapshot" not in run(compiler, "emit-c", source).stdout
    source.write_text(entry + root.replace("task.deadline", "task .  deadline") +
                      "    TALK TO THE HAND task . snapshot(H)\n")
    assert run(compiler, "run", source).stdout == "9\n"
