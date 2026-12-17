"""Reproduce scanner translation with only the generated scanner and runtime."""
from pathlib import Path
import subprocess
import sys
import tempfile


def run(*args):
    p = subprocess.run(args, capture_output=True, timeout=120)
    assert p.returncode == 0 and not p.stderr, (args, p.returncode, p.stderr[:500])
    return p.stdout


with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    a = sys.argv[1]
    source = d / 'flag.arn'
    source.write_text("""WHAT'S IN THIS Flag
    active: bool

IT'S SHOWTIME
    STAY HERE flag = Flag(active = NEGATIVE)
    TALK TO THE HAND !flag.active
""")
    c = d / 'scanner.c'
    c.write_bytes(run(a, 'emit-ir', source))
    run('cc', '-std=c17', c, '-o', d / 'flag')
    assert run(d / 'flag') == b'AFFIRMATIVE\n'

    args = ['scanner-ir', '.', 'src/scanner.arn']
    for file in sorted(Path('src/syntax').glob('*.arn')):
        args.extend(['syntax', file])
    run('cc', '-std=c17', '-Dmain=arnie_tokens', '-c', 'build/scanner.c', '-o', d / 'scanner.o')
    run('cc', '-std=c17', 'tests/scanner_host.c', d / 'scanner.o', '-o', d / 'host')
    isolated = run(d / 'host', *args)
    assert isolated == run(a, 'scanner-ir', 'src/scanner.arn')
    c.write_bytes(isolated)
    run('cc', '-std=c17', c, '-o', d / 'scanner')
    subprocess.run([sys.executable, 'tests/scanner.py', a, d / 'scanner'], check=True)
    for statement in ['STAY HERE x =', 'STAY HERE x: int = NEGATIVE']:
        source.write_text("IT'S SHOWTIME\n    " + statement + "\n")
        bad = subprocess.run([a, 'scanner-ir', source], capture_output=True)
        assert bad.returncode == 1 and not bad.stdout and bad.stderr, bad
        check = subprocess.run([a, 'check-arnie', source], capture_output=True)
        assert bad.stderr == check.stderr
