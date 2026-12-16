"""Check every tag. With a baseline, also measure paired native runs."""
import json
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time


def capture(*args):
    result = subprocess.run(args, check=True, capture_output=True, timeout=30)
    if result.stderr:
        raise RuntimeError(result.stderr)
    return result.stdout


def compare(root, n, compilers):
    table = [(i * i + 17 * i + 23) % 251 for i in range(n)]
    source = root / 'dispatch.arn'
    source.write_text(
        'WHAT THE HELL ARE YOU Token\n' +
        ''.join(f'    Kind{i}\n' for i in range(n)) +
        '\nLEARN IT WELL score(token: Token) int\n    HOW DO I LOOK token\n' +
        ''.join(f'        Kind{i}\n            TAKE IT BACK {table[i]}\n'
                for i in reversed(range(n))) +
        "\nIT'S SHOWTIME\n    TALK TO THE HAND score(Token.Kind0)\n")
    stats = json.loads(capture(compilers[-1], 'check', source, '--stats'))
    assert (stats['match_dispatches'], stats['match_branches']) == (1, n)
    # Feed each tag directly to the generated function, bypassing constructors.
    rounds = 2097152 if len(compilers) == 2 else n
    harness = f'''
int main(void) {{
    for (unsigned i=0; i<{n}; ++i)
        printf("%lld\\n", (long long)fn0((Enum0){{.tag=i}}));
    volatile unsigned tag;
    int64_t sum = 0;
    for (unsigned i=0; i<{rounds}; ++i) {{
        tag = i % {n};
        sum += fn0((Enum0){{.tag=tag}});
    }}
    printf("%lld\\n", (long long)sum);
}}
'''
    expected = ''.join(f'{x}\n' for x in table + [sum(table) * (rounds // n)]).encode()
    for opt in ('-O0', '-O2'):
        runs = {}
        for j, compiler in enumerate(compilers):
            code = capture(compiler, 'emit-c', source)
            c = root / f'program{j}.c'
            c.write_bytes(code[:code.index(b'int main(void)')] + harness.encode())
            exe = c.with_suffix('')
            capture('cc', '-std=c17', opt, c, '-o', exe)
            assert capture(exe) == expected
            runs[exe] = []
            if len(compilers) == 2:
                print(n, opt, compiler, len(code), exe.stat().st_size)
        if len(compilers) == 2:
            for i in range(9):
                for exe in list(runs)[::1 if i % 2 == 0 else -1]:
                    start = time.perf_counter_ns()
                    output = capture(exe)
                    runs[exe].append(round((time.perf_counter_ns() - start) / 1e6, 3))
                    assert output == expected
            for times in runs.values():
                print(statistics.median(times), times)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as directory:
        for size in (2, 16, 128):
            compare(Path(directory), size, sys.argv[1:])
