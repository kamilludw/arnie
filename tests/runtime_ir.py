"""Compare verified programs and isolated runners with the public commands."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

compiler = Path(sys.argv[1]).resolve()


def run(*args, cwd=None, status=0):
    p = subprocess.run(args, cwd=cwd, capture_output=True, timeout=30)
    assert p.returncode == status, (args, p)
    return p.stdout, p.stderr


with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    src = root / 'input.arn'
    code = root / 'out.c'
    exe = root / 'out'

    def compare(path, args=(), status=0, file=None):
        run(compiler, 'fmt', path, '--check')
        for action in ('emit-c', 'emit-ir'):
            c, err = run(compiler, action, path)
            assert c and not err
            assert (c, err) == run(compiler, action, path)
            code.write_bytes(c)
            run('cc', '-std=c17', '-fsanitize=address,undefined', '-fno-sanitize-recover=all', code, '-o', exe)
            if file:
                (root / file).unlink(missing_ok=True)
            result = run(exe, *args, cwd=root, status=status)
            if file:
                result += ((root / file).read_bytes(),)
            if action == 'emit-c':
                expected = result
            else:
                assert b'block0:' in c and result == expected
        return result

    (root / 'raw').write_bytes(bytes(range(256)) * 257)
    assert compare('examples/stream.arn', ('raw', 'copy'), file='copy') == (b'', b'', (root / 'raw').read_bytes())
    compare('examples/stream.arn', ('absent', 'copy'), 2)
    compare('examples/arguments.arn', ('abc',))
    compare('examples/floats.arn')
    src.write_text("""DO IT LEARN IT WELL openTemporary() int
    STAY HERE h, err = ioWriter("tmp")
    WHAT IF THIS IS A DREAM err != NO CHANCE
        TAKE IT BACK 0
    STAY HERE _ = ioWriteChunk(h, bytes.encode("saved"))
    TAKE IT BACK h

IT'S SHOWTIME
    STAY HERE h = openTemporary()
    STAY HERE closed = ioClose(h)
    WHAT IF THIS IS A DREAM closed != NO CHANCE
        TALK TO THE HAND closed == IoError.Argument
    STAY HERE data, err = ioRead("tmp")
    WHAT IF THIS IS A DREAM err == NO CHANCE
        STAY HERE _ = ioWrite("other", data)
    STAY HERE _ = ioStderr(bytes.encode("error"))
    ioStatus(2)
    ioStatus(27)
""")
    assert compare(src, status=27, file='other') == (b'AFFIRMATIVE\n', b'error', b'saved')
    for expr in ('ioRead(7)', 'ioRead('):
        src.write_text(f"IT'S SHOWTIME\n    STAY HERE data, err = {expr}\n")
        assert run(compiler, 'emit-c', src, status=1) == run(compiler, 'emit-ir', src, status=1)

    for action, path in [('test', 'examples/testing.arn'), ('bench', 'examples/benchmark.arn')]:
        native, err = run(compiler, action, path, '--json')
        verified, errors = run(compiler, action + '-ir', path, '--json')
        assert err == errors == b''
        if action == 'test':
            assert native == verified
        else:
            for output in (native, verified):
                item, = json.loads(output)['benchmarks']
                assert item['checksum'] == 499500 and item['operations'] == 576
                assert len(item['samples_ns']) == 9
    src.write_text("""COME OVER AND FIND OUT "failure"
    TALK TO THE HAND "first"
    NO FEAR NEGATIVE

COME OVER AND FIND OUT "success"
    NO FEAR AFFIRMATIVE

LET'S KICK SOME ICE "ignore"
    TAKE IT BACK 7
""")
    assert run(compiler, 'test', src, '--json', status=1) == run(compiler, 'test-ir', src, '--json', status=1)

    # Reuse the whole runner contract, including binary output and trap spans.
    import unittest
    from test_runner import Runner

    class VerifiedRunner(Runner):
        def invoke(self, command, *flags, status=0):
            if command in ('test', 'bench'):
                command += '-ir'
            return super().invoke(command, *flags, status=status)

    assert unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(VerifiedRunner)).wasSuccessful()
