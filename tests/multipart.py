"""Exercise raw bytes, malformed framing and callback semantics on both compilers."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
visitor = """DO IT LEARN IT WELL SHOW(NAME: string, FILE: string, DATA: bytes, LAST: bool) int
    STAY HERE _ = ioStdout(DATA)
    WHAT IF THIS IS A DREAM LAST
        TALK TO THE HAND NAME
        TALK TO THE HAND FILE
    TAKE IT BACK 0

"""
source = visitor + """DO IT LEARN IT WELL MARK(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

IT'S SHOWTIME
    STAY HERE R, E = ioReader("form")
    WHAT IF THIS IS A DREAM E == NO CHANCE
        STAY HERE N, ERR = ioMultipart(R, "xyz", MARK(8192), MARK(128), MARK(9000), SHOW)
        WHAT IF THIS IS A DREAM ERR == NO CHANCE
            TALK TO THE HAND N
        I GUESS NOT
            ioStatus(1)
        STAY HERE _ = ioClose(R)
"""
header = b'Content-Disposition: form-data; name="a"\r\n\r\n'
file = header[:-4] + b'; filename="../target"\r\nContent-Type: application/octet-stream\r\n\r\n'
start = b'--xyz\r\n'
end = b'\r\n--xyz--\r\n'

example = Path("examples/network/multipart.arn")
subprocess.run([compiler, "fmt", example, "--check"], check=True)
run = subprocess.run([compiler, "run", example], capture_output=True, check=True, timeout=10)
assert run.stdout == Path("tests/output/multipart.txt").read_bytes() and not run.stderr, run

with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    os.mkdir('work')
    os.chdir('work')
    path = Path('main.arn')

    def invoke(command, program, code=None):
        path.write_text(program)
        p = subprocess.run([compiler, *command.split(), path], capture_output=True, text=True)
        if code:
            assert p.returncode == 1 and code in p.stderr, p
        else:
            assert not p.returncode and not p.stderr, p
        return p.stdout

    canonical = invoke('fmt --stdout', source)
    assert invoke('fmt --stdout', canonical) == canonical
    call = 'ioMultipart(1, "xyz", 2, 3, 4, SHOW)'
    for expression in [call.replace('"xyz"', '3'), call.replace("SHOW", "4")]:
        invoke('check', visitor + "IT'S SHOWTIME\n    STAY HERE _, _ = " + expression + "\n", "E010")
    invoke('check', visitor + "IT'S SHOWTIME\n    STAY HERE N, E = " + call +
           "\n    TALK TO THE HAND N\n", "E010")
    invoke('check', visitor + "LEARN IT WELL PURE() int\n    STAY HERE _, _ = " + call +
           "\n    TAKE IT BACK 0\n\nIT'S SHOWTIME\n    TALK TO THE HAND PURE()\n", "E018")

    def build(program):
        path.write_text(program)
        subprocess.run([compiler, 'build', path, '-o', 'parse'], check=True)

    def check(body, expected=None):
        Path('form').write_bytes(body)
        p = subprocess.run(['./parse'], capture_output=True)
        assert not p.stderr and p.returncode == int(expected is None), (len(body), p.returncode, p.stderr)
        if expected is not None:
            assert p.stdout == b'8192\n128\n9000\n' + expected, len(body)
        assert not Path('../target').exists()

    build(canonical)
    binary = bytes(range(256)) + b'\r\n--xyz!\r\n--xyz--X\r\n--xy'
    for i in range(len(end)+1):
        data = b'x' * (4096-len(start+header)-i)
        check(start+header+data+b'\r\n'+start+file+binary+end,
              data+b'a\n\n'+binary+b'a\n../target\n2\n')
        check(start+header+data+end, data+b'a\n\n1\n')
    check(start+header+end, b'a\n\n1\n')
    check(start+header+b'X'*8192+end, b'X'*8192+b'a\n\n1\n')
    for i in range(len(end)):
        check(start+header+b'abc'+end[:i])
    for n in [128, 129]:
        padded = header[:-2]+b'X: '+b'x'*(n-len(header)-5)+b'\r\n\r\n'
        check(start+padded+end, b'a\n\n1\n' if n == 128 else None)
    for n in [9000, 9001]:
        prefix = start+header+b'x'*5000+b'\r\n'+start+header
        data = b'y'*(n-len(prefix+end))
        check(prefix+data+end, b'x'*5000+b'a\n\n'+data+b'a\n\n2\n' if n == 9000 else None)
    for bad in [b'', b'junk\r\n\r\n', header.replace(b'name=', b'filename='), header[:-2]+header]:
        check(start+bad+end)
    check(start+header+b'x'*8193+end)
    check(start+header+end+b'extra')
    build(source.replace('TAKE IT BACK 0', 'TAKE IT BACK 1'))
    check(start+header+end)

    if '--measure' in sys.argv:
        build(source.replace('8192', '100000000').replace('9000', '100000001'))
        for size in (1, 64):
            with open('form', 'wb') as out:
                out.write(start+file)
                for _ in range(size):
                    out.write(bytes(range(256))*4096)
                out.write(end)
            with open('actual', 'wb') as out:
                subprocess.run(['/usr/bin/time', '-l' if sys.platform == 'darwin' else '-v', './parse'],
                               stdout=out, check=True)
            with open('actual', 'rb') as result:
                assert result.readline() == b'100000000\n'
                assert result.readline() == b'128\n'
                assert result.readline() == b'100000001\n'
                for _ in range(size):
                    assert result.read(1048576) == bytes(range(256))*4096
                assert result.read() == b'a\n../target\n1\n'
            print(size, 'MiB verified')
