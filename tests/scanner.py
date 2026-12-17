"""Byte-exact scanner fixtures. Run from the project root."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def scan(data):
    source.write_bytes(data)
    result = subprocess.run([sys.argv[1], 'tokens', source], capture_output=True, timeout=5)
    if len(sys.argv) == 3:
        other = subprocess.run([sys.argv[2], source], capture_output=True, timeout=5)
        assert (result.returncode, result.stdout, result.stderr) == (
            other.returncode, other.stdout, other.stderr), data[:80]
    return result


def golden(data, expected):
    result = scan(data)
    assert result.returncode == 0 and not result.stderr, result
    assert result.stdout.decode().splitlines() == expected, (data, result.stdout, expected)


with tempfile.TemporaryDirectory() as tmp:
    source = Path(tmp) / 'test.arn'
    golden(b'', ['EOF 0 0'])
    for item in json.loads(Path('docs/keywords.json').read_text()):
        data = item['keyword'].encode()
        n = len(data)
        golden(data, [f'KEYWORD 0 {n}', f'NL {n} {n}', f'EOF {n} {n}'])
    golden(b'DO IT2 DO  IT', ['NAME 0 2', 'SPACE 2 3', 'NAME 3 6', 'SPACE 6 7',
                              'NAME 7 9', 'SPACE 9 11', 'NAME 11 13', 'NL 13 13', 'EOF 13 13'])
    golden(b'a(\r\n b)\n .c\r\n', ['NAME 0 1', 'OP 1 2', 'BREAK 2 4', 'SPACE 4 5',
            'NAME 5 6', 'OP 6 7', 'BREAK 7 8', 'SPACE 8 9', 'OP 9 10', 'NAME 10 11',
            'NL 11 13', 'EOF 13 13'])
    golden(b'1..2.0!=int', ['INT 0 1', 'OP 1 3', 'FLOAT 3 6', 'OP 6 8',
                             'KEYWORD 8 11', 'NL 11 11', 'EOF 11 11'])
    for value in [r'"é#\n\r\t\{\}\\\""', '"{f("x")}"']:
        n = len(value.encode())
        golden(value.encode(), [f'STRING 0 {n}', f'NL {n} {n}', f'EOF {n} {n}'])
    for data, code in [(b'#\xff', 'utf8'), (b'#\x00', 'nul'), (b'"oops', 'string'),
                       (b'"\\q"', 'escape'), (b'"{"', 'string'), (b'"}"', 'brace'),
                       (b'\tword', 'indent'), (b'        x', 'indent'), (b'  x', 'indent'),
                       (b'\r', 'newline'), (b'([)]', 'delimiter'), (b'@', 'character')]:
        result = scan(data)
        assert result.returncode == 1 and result.stderr == f'{code} at byte 0\n'.encode(), result
    for data, code in [(b'    x', 'indent'), (b'"{}"', 'brace'), (b'"{  }"', 'brace')]:
        result = scan(data)
        assert result.returncode == 1 and result.stderr == f'{code} at byte 0\n'.encode(), result
    for path in [*Path('examples').glob('*.arn'), Path('src/scanner.arn')]:
        data = path.read_bytes()
        result = scan(data)
        assert not result.returncode and not result.stderr, (path, result.stderr)
        offset = 0
        for row in result.stdout.splitlines():
            kind, start, end = row.split()
            assert int(start) == offset <= int(end)
            offset = int(end)
        assert kind == b'EOF' and offset == len(data)
