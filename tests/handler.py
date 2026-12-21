"""Compare recorded responses with queued loopback requests on the same handler."""
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
program = r'''DO IT LEARN IT WELL REPLY(PATH: string, _: int) bytes
    TALK TO THE HAND PATH
    TAKE IT BACK bytes.encode("")

DO IT LEARN IT WELL REQUEST() bytes
    TALK TO THE HAND 1
    TAKE IT BACK bytes.encode("GET /ok HTTP/1.1\r\nHost: a\r\n\r\n")

DO IT LEARN IT WELL CANCEL() bool
    TALK TO THE HAND 2
    TAKE IT BACK NEGATIVE

'''
call = 'ioHttpTest(REQUEST(), CANCEL(), REPLY)'
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / 'test.arn'
    c = path.with_suffix('.c')
    exe = path.with_suffix('')
    pure = """LEARN IT WELL SERVE(_: string, _: int) bytes
    TAKE IT BACK bytes.encode("ok")

IT'S SHOWTIME
    STAY HERE REQ = bytes.encode("")
    STAY HERE _, _ = ioHttpTest(REQ, NEGATIVE, SERVE)
"""
    for prefix, message in [("DO IT ", "E023: unnecessary DO IT"), ("", "E018: callback effect mismatch")]:
        path.write_text(prefix + pure)
        p = subprocess.run([compiler, "check", path], capture_output=True, text=True)
        assert p.returncode == 1 and message in p.stderr, p
        if not prefix:
            assert "reachable effect" in p.stderr and "Add DO IT before" not in p.stderr, p
    for statement, diagnostic in [
        ('_, _ = ioHttpTest(1, CANCEL(), REPLY)', 'E010'),
        ('_, _ = ioHttpTest(REQUEST(), 0, REPLY)', 'E010'),
        ('_, _ = ioHttpTest(REQUEST(), CANCEL(), REQUEST)', 'E021'),
        ('_, _ = ioHttpTest(REQUEST(), CANCEL(), 0)', 'E010'),
        ('_, _ = ioHttpTest()', 'E021'),
        ('DATA, _ = ' + call, 'E020'),
        ('DATA, ERR = ' + call + '\n    STAY HERE _ = ioStdout(DATA)', 'E010'),
        ('_, _ = ioHttpTest(bytes.encode(""), NEGATIVE, REPLY)', 'E018'),
    ]:
        source = "IT'S SHOWTIME\n    STAY HERE " + statement + "\n"
        if diagnostic == 'E018':
            source = "LEARN IT WELL F() int\n    STAY HERE " + statement + """
    TAKE IT BACK 0

IT'S SHOWTIME
    TALK TO THE HAND F()
"""
        path.write_text(program + source)
        p = subprocess.run([compiler, 'check', path], capture_output=True, text=True)
        assert p.returncode == 1 and diagnostic in p.stderr, p
    path.write_text(program + "IT'S SHOWTIME\n    STAY HERE _, _ = " + call + "\n")
    p = subprocess.run([compiler, 'run', path], check=True, capture_output=True)
    assert p.stdout == b"1\n2\n/ok\n" and not p.stderr, p
    source = subprocess.check_output([compiler, 'emit-c', path], text=True)
    c.write_text('#define main generatedMain\n' + source + '\n#undef main\n' +
                 Path('tests/handler.c').read_text())
    flags = ['-O2'] if "--measure" in sys.argv or "--stress" in sys.argv else ['-fsanitize=address,undefined', '-fno-sanitize-recover=all']
    subprocess.run(['cc', '-std=c17', *flags, c, '-o', exe], check=True)
    if "--stress" in sys.argv:
        for iteration in range(500):
            print(iteration + 1, flush=True)
            subprocess.run([exe], check=True, timeout=30)
    else:
        subprocess.run([exe, *sys.argv[2:]], check=True, timeout=30)

example = Path('examples/network/handler.arn')
subprocess.run([compiler, 'fmt', example, '--check'], check=True)
p = subprocess.run([compiler, 'run', example], check=True, capture_output=True)
assert p.stdout == Path('tests/output/handler.txt').read_bytes() and not p.stderr
