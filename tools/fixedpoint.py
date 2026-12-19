"""Exercise the opt-in compiler and an offline recovery in disposable trees."""
import hashlib
import os
from pathlib import Path
import re
import shutil
import statistics
import subprocess as sp
import sys
import tempfile
from time import perf_counter

from tools.bench import rss
from tools.selfcheck import compare

BASE = "00e408e1479ebc18773c825faa74a0851c99e2d2"


def verify_counts(report):
    counts = []
    for line in report.splitlines():
        match = re.fullmatch(rb"ARC allocations=(\d+) live=0 live_bytes=0 retains=\d+ releases=\d+", line)
        if not match:
            raise ValueError(line)
        counts.append(int(match[1]))
    if len(counts) != 2:
        raise ValueError(report)
    return counts


def run(*args, cwd=None, status=0):
    result = sp.run(args, cwd=cwd, capture_output=True, timeout=120)
    if result.returncode != status or (result.stdout if status else result.stderr):
        raise ValueError((args, result.returncode, result.stderr[:500]))
    return result.stderr if status else result.stdout


def link(root, bundle, host, stats=False):
    root.mkdir()
    (root / 'roots.c').write_bytes(bundle)
    (root / 'host.c').write_bytes(host)
    shutil.copy('src/native.h', root)
    cc = ['cc', '-std=c17', '-O2']
    if stats:
        cc.append('-DARNIE_ARC_STATS')
    run(*cc, '-DARNIE_SCANNER', '-Dmain=arnie_tokens', '-c', 'roots.c', '-o', 'scanner.o', cwd=root)
    run(*cc, '-include', 'native.h', '-Dmain=arnie_driver', '-c', 'roots.c', '-o', 'driver.o', cwd=root)
    run(*cc, 'host.c', 'scanner.o', 'driver.o', '-o', 'compiler', cwd=root)
    return root / 'compiler'


def artifacts(compiler):
    data = {'roots.c': run(compiler, 'rebuild-c')}
    for path in sorted(Path('examples').glob('*.arn')):
        data[str(path)] = run(compiler, 'fmt', path, '--stdout')
        status = int(path.name == 'interfaces.arn')
        data[str(path) + ('.err' if status else '.c')] = run(compiler, 'emit-c', path, status=status)
    return data


def main(tmp):
    base = tmp / 'fallback'
    base.mkdir()
    sp.run(['tar', '-xf', '-'], input=run('git', 'archive', BASE), cwd=base, check=True)
    sp.run(['make', 'independent'], cwd=base, check=True)
    old = base / 'build/independent'
    mixed = base / 'build/arnie'
    candidate = Path('build/arnie').resolve()
    host = run(candidate, 'independent-host')
    source = tmp / 'source'
    for folder in ('src/syntax', 'examples', 'tests/output'):
        shutil.copytree(folder, source / folder)
    for name in ('src/scanner.arn', 'src/driver.arn', 'src/native.h', 'tests/independent.py', 'tests/rebuild.py'):
        shutil.copy(name, source / name)
    # Keep the frozen mixed compiler on its own language generation.
    # The new roots are checked against both generations of the corpus.
    legacy = tmp / 'legacy'
    shutil.copytree('tests/legacy/examples', legacy / 'examples')
    for name in ('src', 'tests'):
        (legacy / name).symlink_to(source / name)
    os.chdir(source)
    initial = (b'#ifdef ARNIE_SCANNER\n' + run(old, 'scanner-ir', 'src/scanner.arn') +
               b'#else\n' + run(old, 'driver-project-ir', 'src/driver.arn') + b'#endif\n')
    compiler = link(tmp / '1', initial, host)
    previous = None
    compare({'roots.c': initial}, {'roots.c': run(compiler, 'rebuild-c')})
    for stage in ('2', '3'):
        bundle = run(compiler, 'rebuild-c')
        compiler = link(tmp / stage, bundle, host)
        current = artifacts(compiler)
        compare({'roots.c': bundle}, {'roots.c': current['roots.c']})
        if previous is not None:
            compare(previous, current)
        previous = current
        print('Stage', stage, len(current), 'artifacts, roots', len(bundle),
              hashlib.sha256(bundle).hexdigest(), flush=True)
        sp.run([sys.executable, 'tests/independent.py', mixed, compiler], cwd=legacy, check=True)
        sp.run([sys.executable, 'tests/independent.py', candidate, compiler],
               env=dict(os.environ, ARNIE_NAMES='compat'), check=True)
        sp.run([sys.executable, 'tests/rebuild.py', compiler], check=True)

    tracked = link(tmp / 'tracked', bundle, host, stats=True)
    result = sp.run([tracked, 'rebuild-c'], check=True, capture_output=True, timeout=120)
    compare({'roots.c': bundle}, {'roots.c': result.stdout})
    # Each root runs the translated scanner and its enclosing driver.
    rows = result.stderr.splitlines(keepends=True)
    print('Scanner and driver allocations per root', verify_counts(b''.join(rows[:2])),
          verify_counts(b''.join(rows[2:])))
    samples = []
    for _ in range(3):
        start = perf_counter()
        output = run(compiler, 'rebuild-c')
        samples.append(perf_counter() - start)
        compare({'roots.c': bundle}, {'roots.c': output})
    print('Rebuild seconds', samples, 'median', statistics.median(samples),
          'peak RSS bytes', rss([compiler, 'rebuild-c']))

    # Relink with only the saved C and private header. No installed Arnie needed.
    recovery = link(tmp / 'offline', bundle, host)
    compare({'roots.c': bundle}, {'roots.c': run(recovery, 'rebuild-c')})
    compare({'fallback': b'42\n'}, {'fallback': run(mixed, 'run', 'examples/linked.arn', cwd=base)})
    print('Offline link and fallback passed', BASE)


if __name__ == '__main__':
    here = Path.cwd()
    with tempfile.TemporaryDirectory() as directory:
        try:
            main(Path(directory).resolve())
        finally:
            os.chdir(here)
