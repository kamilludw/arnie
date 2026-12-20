"""Check manifest boundary values, failure spans, ownership and formatting."""
from pathlib import Path
import subprocess as sp
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
schema = """WHAT'S IN THIS PROJECT
    NAME: string
    JOBS: int
    DEBUG: bool

"""
program = schema + r'''DO IT LEARN IT WELL MARK(S: string) string
    TALK TO THE HAND "once"
    TAKE IT BACK string.concat(S, "")

LEARN IT WELL READ(S: string) PROJECT?
    TAKE IT BACK string . tomlDecode ( S , PROJECT )

IT'S SHOWTIME
    STAY HERE S = "# sample\r\nname=\"😀\\u0000\\u007f\\n\\\"\\\\#\" # note\r\njobs=-9223372036854775808\ndebug=false"
    TALK TO THE HAND string.tomlIssue(S, PROJECT) == NO CHANCE
    STAY HERE P = READ(MARK(S))
    WHAT IF THIS IS A DREAM P != NO CHANCE
        STAY HERE OUT = string.tomlWrite(P)
        WHAT IF THIS IS A DREAM OUT != NO CHANCE
            TALK TO THE HAND OUT
            STAY HERE COPY = READ(OUT)
            WHAT IF THIS IS A DREAM COPY != NO CHANCE
                TALK TO THE HAND COPY.NAME == P.NAME
                TALK TO THE HAND COPY.JOBS == P.JOBS
                TALK TO THE HAND COPY.DEBUG == P.DEBUG
'''
expected = ['AFFIRMATIVE', 'once', r'name = "😀\u0000\u007f\u000a\"\\#"',
            'jobs = -9223372036854775808', 'debug = false', ''] + ['AFFIRMATIVE'] * 3
for i, (source, error) in enumerate([
    ('name="😀"\r\n name', '14..18: duplicate key'),
    ('jobs=9223372036854775808', '5..24: expected int'),
    ('jobs=01', '5..7: expected int'),
    ('jobs=false', '5..10: expected int'),
    ('debug=0', '6..7: expected bool'),
    ('name=3', '5..6: expected string'),
    ('name="x" extra', '9..10: expected newline'),
    ('name="bad', '5..9: invalid string'),
    (r'name="\/"', '5..8: invalid string'),
    (r'name="\ud800\udc00"', '5..18: invalid string'),
    ('name', '4..4: expected ='),
    ('name="ok"', '9..9: missing JOBS'),
    ('NAME="ok"', '0..4: unknown key'),
    ('[package]', '0..1: expected key'),
    ('#\r', '1..2: expected newline'),
    ('', '0..0: missing NAME'),
]):
    s = source.replace('\\', '\\\\').replace('"', '\\"').replace('\r', '\\r').replace('\n', '\\n')
    program += f'''    STAY HERE WHY{i} = string.tomlIssue("{s}", PROJECT)
    WHAT IF THIS IS A DREAM WHY{i} != NO CHANCE
        TALK TO THE HAND WHY{i}
    TALK TO THE HAND READ("{s}") == NO CHANCE
'''
    expected.extend(['bytes ' + error, 'AFFIRMATIVE'])

with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp, 'main.arn')

    def run(*args):
        return sp.run(args, cwd=tmp, capture_output=True, text=True)

    path.write_text(program)
    for step in range(2):
        c = run(compiler, 'emit-c', path)
        assert not c.returncode and not c.stderr, c.stderr
        Path(tmp, 'main.c').write_text(c.stdout)
        cc = run('cc', '-std=c17', '-DARNIE_ARC_STATS', '-fsanitize=address,undefined',
                 '-fno-sanitize-recover=all', 'main.c')
        assert not cc.returncode and not cc.stderr, cc.stderr
        p = run('./a.out')
        assert not p.returncode and 'live=0 live_bytes=0' in p.stderr, p
        assert p.stdout.splitlines() == expected, p
        fmt = run(compiler, 'fmt', path, '--stdout')
        assert not fmt.returncode and (not step or fmt.stdout == path.read_text()), fmt
        path.write_text(fmt.stdout)

    for expr, code in [
        ('string.tomlDecode(1, PROJECT)', 'E010'),
        ('string.tomlDecode("", int)', 'E017'),
        ('string.tomlDecode("", BAD)', 'E017'),
        ('string.tomlWrite(1)', 'E017'),
        ('string.tomlIssue("", PROJECT', 'E021'),
        ('string.tomlDecode("", PROJECT).NAME', 'E010'),
    ]:
        path.write_text(schema + "WHAT'S IN THIS BAD\n    N: int?\n\nIT'S SHOWTIME\n    STAY HERE X = " +
                        expr + '\n    TALK TO THE HAND X == NO CHANCE\n')
        p = run(compiler, 'emit-c', path)
        assert p.returncode == 1 and not p.stdout and code in p.stderr, (expr, p)

example = "examples/config/project.arn"
sp.run([compiler, "fmt", example, "--check"], check=True)
result = sp.run([compiler, "run", example], check=True, capture_output=True)
assert not result.stderr and result.stdout == Path("tests/output/project.txt").read_bytes(), result
