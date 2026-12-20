"""Run the native codec and check exact text, diagnostics, cleanup and formatting."""
import subprocess as sp
import sys
import tempfile
from pathlib import Path

compiler = Path(sys.argv[1]).resolve()
program = r'''WHAT'S IN THIS EVENT
    TEXT: string
    NEXT: STATE
    SCORE: float?

WHAT THE HELL ARE YOU STATE
    READY
    DONE(int, string, bool)

DO IT LEARN IT WELL MARK(S: string) string
    TALK TO THE HAND "once"
    TAKE IT BACK string.concat(S, "")

LEARN IT WELL READ(S: string) EVENT?
    TAKE IT BACK string . jsonDecode ( S , EVENT )

IT'S SHOWTIME
    STAY HERE E = READ(MARK("\{\"NEXT\":[\"DONE\",-9223372036854775808,\"a\\u0000😀\",true],\"TEXT\":\"ok\",\"SCORE\":1e1\}"))
    WHAT IF THIS IS A DREAM E != NO CHANCE
        STAY HERE OUT = string.jsonWrite(E)
        WHAT IF THIS IS A DREAM OUT != NO CHANCE
            TALK TO THE HAND OUT
            TALK TO THE HAND list.length(string.jsonParse(OUT))
    STAY HERE R = string.jsonDecode("[\"READY\"]", STATE)
    WHAT IF THIS IS A DREAM R != NO CHANCE
        TALK TO THE HAND R == STATE.READY
    STAY HERE U = string.jsonWrite(STATE.READY)
    WHAT IF THIS IS A DREAM U != NO CHANCE
        TALK TO THE HAND U
'''
expected = ['once', r'{"TEXT":"ok","NEXT":["DONE",-9223372036854775808,"a\u0000😀",true],"SCORE":10}',
            '21', 'AFFIRMATIVE', '["READY"]']
for i, (source, issue) in enumerate([
    ('{"TEXT":"x","NEXT":["DONE",9223372036854775808]}', '$.NEXT[1]: expected int'),
    ('{"TEXT":"x","NEXT":["DONE",1,"x",0]}', '$.NEXT[3]: expected bool'),
    ('{"NEXT":["READY",0]}', '$.NEXT: extra payload'),
    ('{"NEXT":["DONE"]}', '$.NEXT[1]: expected int'),
    ('{"NEXT":["BAD"]}', '$.NEXT[0]: unknown variant'),
    ('{"TEXT":null}', '$.TEXT: expected string'),
    ('{"SCORE":1e999}', '$.SCORE: expected float'),
    ('{"OTHER":0}', '$: unknown field'),
    ('{"TEXT":"a","TEXT":2}', 'byte 12: duplicate key'),
    ('[]', '$: expected object'),
]):
    s = ''.join('\\'+c if c in '{}"' else c for c in source)
    program += f'''    STAY HERE ERR{i} = string.jsonIssue("{s}", EVENT)
    WHAT IF THIS IS A DREAM ERR{i} != NO CHANCE
        TALK TO THE HAND ERR{i}
    TALK TO THE HAND string.jsonDecode("{s}", EVENT) == NO CHANCE
'''
    expected.extend([issue, 'AFFIRMATIVE'])

with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp, 'main.arn')
    def run(*args):
        return sp.run(args, cwd=tmp, capture_output=True, text=True)

    path.write_text(program)
    for step in range(2):
        c = run(compiler, 'emit-c', path)
        assert not c.returncode and not c.stderr, c.stderr
        Path(tmp, 'main.c').write_text(c.stdout)
        cc = run('cc', '-std=c17', '-DARNIE_ARC_STATS', 'main.c')
        assert not cc.returncode and not cc.stderr, cc.stderr
        p = run('./a.out')
        assert not p.returncode and 'live=0 live_bytes=0' in p.stderr, p
        assert p.stdout.splitlines() == expected, p
        fmt = run(compiler, 'fmt', path, '--stdout')
        assert not fmt.returncode and (not step or fmt.stdout == path.read_text()), fmt
        path.write_text(fmt.stdout)

    for expr, code in [
        ('string.jsonDecode(1, EVENT)', 'E010'),
        ('string.jsonDecode("", int)', 'E017'),
        ('string.jsonDecode("", BAD)', 'E017'),
        ('string.jsonDecode("", READER)', 'E017'),
        ('string.jsonWrite(1)', 'E017'),
        ('string.jsonDecode("", EVENT', 'E021'),
        ('string.jsonDecode("", EVENT).TEXT', 'E010'),
    ]:
        path.write_text(program.split("DO IT")[0] + "TRUST ME READER\n    LEARN IT WELL GET() int\n\nWHAT'S IN THIS BAD\n    RAW: bytes\n\nIT'S SHOWTIME\n    STAY HERE X = " + expr + '\n    TALK TO THE HAND X == NO CHANCE\n')
        p = run(compiler, 'emit-c', path)
        assert p.returncode == 1 and not p.stdout and code in p.stderr, (expr, p)
