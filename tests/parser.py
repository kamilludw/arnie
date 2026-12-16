"""Exercise the standalone syntax pass separately from bootstrap checking."""
from pathlib import Path
import subprocess
import sys
import tempfile


def parse(path, status=0):
    result = subprocess.run([sys.argv[1], 'parse', path], capture_output=True, timeout=10)
    assert result.returncode == status, (path, result.stderr)
    if not status:
        assert not result.stderr
    return result


for path in [*Path('examples').rglob('*.arn'), Path('src/scanner.arn'), Path('src/syntax/parser.arn')]:
    data = path.read_bytes()
    result = parse(path)
    assert result.stdout == parse(path).stdout
    stack = []
    for i, row in enumerate(result.stdout.splitlines()):
        index, kind, start, end, first = row.split()
        assert int(index) == i and 0 <= int(start) <= int(end) <= len(data)
        cursor = i
        while cursor > int(first):
            cursor, lo, hi = stack.pop()
            assert int(start) <= lo <= hi <= int(end)
        assert cursor == int(first)
        stack.append((cursor, int(start), int(end)))
    assert stack == [(0, 0, len(data))] and kind == b'module'

with tempfile.TemporaryDirectory() as tmp:
    source = Path(tmp) / 'input.arn'
    for bad in ['IT\'S SHOWTIME\nTALK TO THE HAND 1', 'REPEAT\n    GO ON',
                'LEARN IT WELL f(x int) int\n    TAKE IT BACK x',
                'WHAT\'S IN THIS R\n    TALK TO THE HAND 1',
                "IT'S SHOWTIME\n    I GUESS NOT\n        GO ON",
                "IT'S SHOWTIME\n    TALK TO THE HAND 1 < 2 < 3",
                "IT'S SHOWTIME\n    TALK TO THE HAND (1]"]:
        source.write_text(bad)
        assert b'at byte' in parse(source, 1).stderr
    source.write_bytes("# é\r\nIT'S SHOWTIME\r\n    TALK TO THE HAND +\r\n    TALK TO THE HAND 4".encode())
    result = parse(source, 1)
    assert result.stderr == b'expected expression at byte %d\n' % source.read_bytes().index(b'+')
    assert b' print ' in result.stdout
    source.write_text("IT'S SHOWTIME\n    TALK TO THE HAND 1 - 2 - 3")
    assert [r.split()[1] for r in parse(source).stdout.splitlines()] == [
        b'INT', b'INT', b'-', b'INT', b'-', b'print', b'entry', b'module']
    for depth in (256, 257):
        source.write_text("IT'S SHOWTIME\n    TALK TO THE HAND " + "!" * depth + "AFFIRMATIVE")
        if depth == 256:
            assert parse(source).stdout.count(b' unary! ') == depth
        else:
            assert parse(source, 1).stderr == b'expected shallower expression at byte 292\n'
    for depth in (128, 129):
        source.write_text("IT'S SHOWTIME\n" + ''.join("    " * i + "REPEAT\n" for i in range(1, depth))
                          + "    " * depth + "GO ON")
        if depth == 128:
            assert parse(source).stdout.count(b' loop ') == 127
        else:
            assert parse(source, 1).stderr.startswith(b'expected shallower block at byte ')

    # Skip entire nested suites, even when their contents are malformed.
    bad = b'LEARN IT WELL f(x int) int\r\n    REPEAT\r\n        TAKE IT BACK +\r\n'
    prefix = '# é\r\n'.encode()
    for n in (15, 16, 17, 10000):
        source.write_bytes(prefix + bad * n + b"IT'S SHOWTIME\n    TALK TO THE HAND 1\n")
        result = parse(source, 1)
        assert result.stderr == b''.join(
            b'expected : at byte %d\n' % (len(prefix) + len(bad) * i + bad.index(b'int'))
            for i in range(min(n, 16)))
        assert (b' print ' in result.stdout) == (n < 16)
        assert b' module ' not in result.stdout
        assert result.stdout == parse(source, 1).stdout

    # The missing suite has already consumed NL. Preserve its sibling.
    source.write_text("LEARN IT WELL f() int\nIT'S SHOWTIME\n    TALK TO THE HAND +\n")
    assert parse(source, 1).stderr == (
        b'expected INDENT at byte 22\nexpected expression at byte 57\n')
