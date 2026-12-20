"""Check native logging, including argument order, JSON escaping and disabled calls."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile


def run(*args, error=None):
    p = subprocess.run([sys.argv[1], *args], text=True, capture_output=True, timeout=20)
    if error:
        assert p.returncode == 1 and error in p.stderr and not p.stdout, p
    else:
        assert not p.returncode and not p.stderr, p
    return p.stdout


support = """DO IT LEARN IT WELL CLOCK() int
    TALK TO THE HAND "clock"
    TAKE IT BACK -9223372036854775808

DO IT LEARN IT WELL SINK(S: string) bool
    STAY HERE E = ioStdout(bytes.encode(S))
    TAKE IT BACK E == NO CHANCE

DO IT LEARN IT WELL MARK(S: string) string
    TALK TO THE HAND S
    TAKE IT BACK S

"""
args = '"warn", "error", CLOCK, SINK, "msg"'
entry = "IT'S SHOWTIME\n"
pairs = ''.join(f', "k{i}", {i}' for i in range(32))
with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / 'main.arn'
    for inputs, code in [
        ('', 'E021'), (args + ', "key"', 'E021'), (args + ', 1, 2', 'E010'),
        (args + ', "bad", bytes.encode("x")', 'E010'),
        (args + pairs + ', "extra", 0', 'E021'),
        (args.replace('CLOCK', 'SINK'), 'E021'),
        (args.replace('SINK', 'MARK'), 'E010'),
        (args.replace('"warn"', '1'), 'E010'),
    ]:
        path.write_text(support + entry + f"    STAY HERE _ = ioLog({inputs})\n")
        run('emit-c', path, error=code)
    path.write_text(support + f"LEARN IT WELL PURE() IoError?\n    TAKE IT BACK ioLog({args})\n" + entry + "    STAY HERE _ = PURE()\n")
    run('check', path, error='E018')
    path.write_text(support + entry + f"    ioLog({args})\n")
    run('check', path, error='E020')
    path.write_text(support + entry + r'''    STAY HERE _ = ioLog(MARK("debug"), MARK("warn"), CLOCK, SINK, MARK("message"), MARK("key"), MARK("value"), "ratio", 1.5, "text", "π\n\t\"\\")
    STAY HERE _ = ioLog("error", "warn", CLOCK, SINK, MARK("disabled"))
    STAY HERE _ = ioLog("info", "info", CLOCK, SINK, "empty")
''' + f"    STAY HERE _ = ioLog({args}{pairs})\n")
    run('fmt', path)
    run('fmt', path, '--check')
    lines = run('run', path).splitlines()
    assert lines[:6] == ['debug', 'warn', 'message', 'key', 'value', 'clock'], lines
    assert json.loads(lines[6]) == dict(time=-(2**63), level='warn', message='message',
                                        fields=dict(key='value', ratio=1.5, text='π\n\t"\\'))
    assert lines[7:9] == ['disabled', 'clock'] and json.loads(lines[9])['fields'] == {}
    assert lines[10] == 'clock' and json.loads(lines[11])['fields'] == {f'k{i}': i for i in range(32)}
    assert len(lines) == 12
    for invalid in [args.replace('warn', 'WARN'), args.replace('error', 'other'),
                    args + ', "x", 1, "x", 2', args + ', "x", 1.0 / 0.0']:
        path.write_text(support + entry + f"""    STAY HERE ERR = ioLog({invalid})
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TALK TO THE HAND ERR == IoError.Argument
""")
        assert run('run', path) == 'AFFIRMATIVE\n'

example = 'examples/logging/event.arn'
run('fmt', example, '--check')
golden = Path('tests/output/event.txt').read_text()
assert run('run', example) == golden
assert run('run', example, '--', '42') == golden.replace('1700000000000', '42')
