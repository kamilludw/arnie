"""Check host signatures, error guards and loopback boundaries."""
from pathlib import Path
import subprocess
import sys
import tempfile

compiler = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "main.arn"
    for statement, code in [
        ('STAY HERE _, _ = ioTcpListen("0")', 'E010'),
        ('STAY HERE _, _ = ioTcpRead(1, 1)', 'E021'),
        ('STAY HERE H, _ = ioTcpListen(0)', 'E020'),
        ('STAY HERE H, E = ioTcpListen(0)\n    TALK TO THE HAND H', 'E010'),
        ('STAY HERE _, _ = ioTcpWrite(0, "a", 0)', 'E010'),
        ('STAY HERE _, _ = ioTcpListen(0)', 'E018'),
    ]:
        if code == 'E018':
            path.write_text(f"""LEARN IT WELL PURE() int
    {statement}
    TAKE IT BACK 0

IT'S SHOWTIME
    TALK TO THE HAND PURE()
""")
        else:
            path.write_text("IT'S SHOWTIME\n    " + statement + "\n")
        p = subprocess.run([compiler, "check", path], capture_output=True, text=True)
        assert p.returncode == 1 and code in p.stderr, p

    path.write_text("""DO IT LEARN IT WELL ARG(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

DO IT LEARN IT WELL CHECK() int
    STAY HERE H, E = ioTcpListen(0)
    WHAT IF THIS IS A DREAM E != NO CHANCE
        TAKE IT BACK -1
    STAY HERE PORT, P = ioTcpPort(H)
    WHAT IF THIS IS A DREAM P != NO CHANCE
        TAKE IT BACK -2
    STAY HERE C, CONNECT = ioTcpConnect(PORT, 2000)
    WHAT IF THIS IS A DREAM CONNECT != NO CHANCE
        TAKE IT BACK -3
    STAY HERE S, ACCEPT = ioTcpAccept(H, 2000)
    WHAT IF THIS IS A DREAM ACCEPT != NO CHANCE
        TAKE IT BACK -4
    STAY HERE _, T = ioTcpRead(S, ARG(1), ARG(5))
    WHAT IF THIS IS A DREAM T != NO CHANCE
        TALK TO THE HAND T == IoError.Timeout
    STAY HERE EMPTY, ZERO = ioTcpRead(S, 0, 0)
    WHAT IF THIS IS A DREAM ZERO == NO CHANCE
        TALK TO THE HAND bytes.length(EMPTY)
    STAY HERE N, W = ioTcpWrite(C, bytes.encode(""), 0)
    WHAT IF THIS IS A DREAM W == NO CHANCE
        TALK TO THE HAND N
""")
    calls = ["ioTcpListen(-1)", "ioTcpListen(65536)", "ioTcpConnect(0, 1)",
             "ioTcpConnect(PORT, -1)", "ioTcpAccept(S, 1)", "ioTcpRead(H, 1, 1)",
             "ioTcpWrite(H, bytes.encode(\"a\"), 1)", "ioReadSome(C, 1)",
             "ioWriteSome(C, bytes.encode(\"a\"))", "ioOffset(S)", "ioTcpRead(C, -1, 1)"]
    with path.open("a") as out:
        for i, call in enumerate(calls):
            out.write(f"""    STAY HERE _, BAD{i} = {call}
    WHAT IF THIS IS A DREAM BAD{i} != NO CHANCE
        TALK TO THE HAND BAD{i} == IoError.Argument
""")
        out.write("""    TAKE IT BACK H

IT'S SHOWTIME
    STAY HERE STALE = CHECK()
    STAY HERE ISSUE = ioClose(STALE)
    WHAT IF THIS IS A DREAM ISSUE != NO CHANCE
        TALK TO THE HAND ISSUE == IoError.Argument
""")
    p = subprocess.run([compiler, "run", path], capture_output=True, text=True, timeout=15)
    expected = '1\n5\nAFFIRMATIVE\n0\n0\n' + 'AFFIRMATIVE\n' * (len(calls) + 1)
    assert p.returncode == 0 and p.stdout == expected and not p.stderr, p

    # No unused timeout constant in generated drivers built with -Werror.
    path.write_text("IT'S SHOWTIME\n    ioStatus(0)\n")
    source = subprocess.check_output([compiler, "emit-c", path], text=True)
    assert "static const OptIoError ioTimeoutError" not in source

    # Only programs using TCP gain an extra match arm.
    legacy = """IT'S SHOWTIME
    # ioTcpListen(0)
    TALK TO THE HAND "STAY HERE S, E = ioTcpListen(0)"
    STAY HERE _, E = ioArgument(-1)
    WHAT IF THIS IS A DREAM E != NO CHANCE
        HOW DO I LOOK E
            Argument
                TALK TO THE HAND 1
            Encoding
                TALK TO THE HAND 2
            Path
                TALK TO THE HAND 3
            Open
                TALK TO THE HAND 4
            Read
                TALK TO THE HAND 5
            Write
                TALK TO THE HAND 6
"""
    path.write_text(legacy)
    subprocess.run([compiler, "check", path], check=True)
    network = legacy.replace('    # ', '    STAY HERE _, _ = ')
    path.write_text(network)
    p = subprocess.run([compiler, "check", path], capture_output=True, text=True)
    assert p.returncode == 1 and "E024" in p.stderr, p
    path.write_text(network + "            Timeout\n                TALK TO THE HAND 7\n")
    subprocess.run([compiler, "check", path], check=True)
