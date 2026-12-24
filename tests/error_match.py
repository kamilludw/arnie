"""Changing only a caller body must recheck the imported IoError match."""
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()


def invoke(*args, error=None):
    p = subprocess.run([compiler, *args], cwd=root, capture_output=True, text=True)
    if error:
        assert p.returncode == 1 and error in p.stderr and not p.stdout, p
    else:
        assert p.returncode == 0 and not p.stderr, p
    return p.stdout


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    module = root / "ERRORS" / "code.arn"
    module.parent.mkdir()
    legacy = """## Return a numeric error code.
TURN IT ON LEARN IT WELL CODE(E: IoError) int
    HOW DO I LOOK E
        Argument
            TAKE IT BACK 1
        Encoding
            TAKE IT BACK 2
        Path
            TAKE IT BACK 3
        Open
            TAKE IT BACK 4
        Read
            TAKE IT BACK 5
        Write
            TAKE IT BACK 6
"""
    module.write_text(legacy)
    main = root / "main.arn"
    plain = """I HAVE DETAILED FILES ERRORS

IT'S SHOWTIME
    STAY HERE _, _, _, _ = ioRun(["/bin/true"], [], 0)
    TALK TO THE HAND ERRORS.CODE(IoError.Read)
"""
    timed = plain.replace('ioRun(', 'ioRunTimed(').replace('[], 0)', '[], 0, 0)')
    build = ('build', 'main.arn', '-o', 'app', '--cache', 'cache')
    main.write_text(plain)
    invoke(*build)
    assert 'hit ERRORS' in invoke('explain', 'main.arn', '--cache', 'cache')
    main.write_text(timed)
    missing = 'E024: missing match arm'
    invoke('check', 'main.arn', error=missing)
    invoke(*build, error=missing)
