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

    timeout = "        Timeout\n            TAKE IT BACK 7\n"
    stable = legacy.replace("        Argument", timeout + "        Argument")
    module.write_text(stable)
    invoke('fmt', module, '--check')
    assert invoke('fmt', module, '--stdout') == stable
    for source in (plain, timed, plain):
        main.write_text(source)
        invoke(*build)
        assert subprocess.check_output([root / 'app']) == b'5\n'
        assert 'hit ERRORS' in invoke('explain', 'main.arn', '--cache', 'cache')
        c = invoke('emit-c', 'main.arn')
        assert ('static const OptIoError ioTimeoutError' in c) == (source == timed)
        for broken, diagnostic in (
            (stable + timeout, 'E009: duplicate match arm'),
            (stable.replace('        Write\n            TAKE IT BACK 6\n', ''), missing),
            (stable.replace('Timeout', 'Late'), 'E024: unknown variant in match'),
            (stable.replace('Timeout', 'Timeout()'), 'E024: unit variant takes no parentheses'),
            (stable.replace('BACK 7', 'BACK "late"'), 'E022: return type does not match function signature'),
        ):
            module.write_text(broken)
            invoke('check', 'main.arn', error=diagnostic)
        module.write_text(stable)
    main.write_text(plain.replace('IoError.Read', 'IoError.Timeout'))
    invoke('check', 'main.arn', error='E024: unknown variant')

    # A network dependency can select the seventh tag without opening sockets.
    net = root / "NET"
    net.mkdir()
    (net / "listen.arn").write_text("""## Listen on an ephemeral port.
TURN IT ON DO IT LEARN IT WELL LISTEN() void
    STAY HERE _, _ = ioTcpListen(0)
    TAKE IT BACK
""")
    main.write_text("I HAVE DETAILED FILES NET\n" + plain + "    NET.LISTEN()\n")
    invoke('check', 'main.arn')
    module.write_text(legacy)
    invoke('check', 'main.arn', error=missing)
