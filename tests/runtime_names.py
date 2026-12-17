"""User functions take precedence over host builtins, in every module."""
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
import sys

with TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root / 'host').mkdir()
    (root / 'host/api.arn').write_text("""## Read number.
TURN IT ON LEARN IT WELL ioRead(n: int) int
    TAKE IT BACK n + 1
""")
    (root / 'main.arn').write_text("""I HAVE DETAILED FILES host

LEARN IT WELL ioRead(n: int) int
    TAKE IT BACK n - 1

IT'S SHOWTIME
    TALK TO THE HAND host.ioRead(41)
    TALK TO THE HAND ioRead(40)
""")
    for mode in ('emit-c', 'emit-ir'):
        c = run([sys.argv[1], mode, root], stdout=-1, check=True)
        run(['cc', '-std=c17', '-x', 'c', '-', '-o', root / 'run'], input=c.stdout, check=True)
        assert run([root / 'run'], stdout=-1, check=True).stdout == b'42\n39\n'
    with (root / 'host/api.arn').open('a') as api:
        api.write('\nCOME OVER AND FIND OUT "skip"\n    NO FEAR NEGATIVE\n')
    (root / 'suite.arn').write_text("""I HAVE DETAILED FILES host

COME OVER AND FIND OUT "root"
    NO FEAR host.ioRead(41) == 42
""")
    for mode in ('test', 'test-ir'):
        assert run([sys.argv[1], mode, root], stdout=-1, check=True).stdout == b'PASS root\n1 passed, 0 failed\n'
