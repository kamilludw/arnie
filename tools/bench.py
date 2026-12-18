"""Compare two Arnie compilers on the same machine. Validate all measured output."""
import argparse
import hashlib
import json
import os
import platform
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path


GRAMMARS = ("legacy", "uppercase")


def identifier(word, grammar):
    if grammar not in GRAMMARS:
        raise ValueError(f"unknown identifier grammar {grammar!r}")
    return word.upper() if grammar == "uppercase" else word


def names(n, grammar="legacy"):
    prefix = identifier("x", grammar)
    return ("IT'S SHOWTIME\n" +
            ''.join(f'    STAY HERE {prefix}{i} = {i}\n' for i in range(n)) +
            ''.join(f'    STAY HERE _ = {prefix}{i}\n' for i in range(n)))


def kernel(n, grammar="legacy"):
    state = identifier("state", grammar)
    counter = identifier("n", grammar)
    result = 1
    for _ in range(n):
        result = result * 48271 % 2147483647
    return f"""IT'S SHOWTIME
    LIQUID METAL {state} = 1
    LIQUID METAL {counter} = {n}
    REPEAT {counter} > 0
        {state} = {state} * 48271 % 2147483647
        {counter} -= 1
    TALK TO THE HAND {state}
""", f'{result}\n'.encode()


def stats(times):
    median = statistics.median(times)
    mad = statistics.median(abs(t - median) for t in times)
    return dict(median_ms=round(median,4),mad_ms=round(mad,4),samples_ms=times)


def slow(base, current):
    threshold = max(1, .15*base['median_ms'], 4*(base['mad_ms']+current['mad_ms']))
    return current['median_ms']-base['median_ms'] > threshold


def run(cmd, expected):
    start = time.perf_counter_ns()
    completed = subprocess.run(cmd, capture_output=True, timeout=60)
    ms = (time.perf_counter_ns()-start)/1e6
    if completed.returncode or completed.stderr or completed.stdout != expected:
        raise RuntimeError(f'{cmd}: exit {completed.returncode}, expected {expected[:100]!r}, '
                           f'got {completed.stdout[:100]!r}, stderr {completed.stderr[:500]!r}')
    return round(ms,4)


def rss(cmd):
    # A fresh helper process gives each child its own high-water mark.
    probe = """import resource,subprocess,sys
subprocess.run(sys.argv[1:],check=True,stdout=subprocess.DEVNULL,timeout=60)
print(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
"""
    value = int(subprocess.check_output([sys.executable,'-c',probe,*cmd],timeout=65))
    return value if sys.platform=='darwin' else value*1024


def measure(compilers, folder, repeats, grammars=None):
    if grammars is None:
        grammars = {key: "legacy" for key in compilers}
    if grammars.keys() != compilers.keys():
        raise ValueError("select a grammar for each measured compiler")
    tasks, reports, inputs = {}, {}, {}
    for index, (key, exe) in enumerate(compilers.items()):
        # Each timed command must still see its own spelling after setup.
        directory = folder / str(index)
        directory.mkdir()
        grammar = grammars[key]
        source, answer = kernel(3000000, grammar)
        program = directory / 'kernel.arn'
        program.write_text(source)
        inputs[program] = source.encode()
        binary = folder/key
        jobs = tasks[key] = {}
        for n in (500,1000,2000,4000):
            path = directory/f'names-{n}.arn'
            inputs[path] = names(n, grammar).encode()
            path.write_bytes(inputs[path])
            jobs[f'check_{n}'] = ([exe,'check',path],b'')
        jobs['format_4000'] = ([exe,'fmt',path,'--check'],b'')
        jobs['native_build'] = ([exe,'build',program,'-o',binary],b'')
        jobs['runtime'] = ([binary],answer)
        emitted = subprocess.check_output([exe,'emit-c',program],timeout=60)
        run([exe,'emit-c',program],emitted)
        hashes = {p.name: hashlib.sha256(data).hexdigest() for p, data in inputs.items() if p.parent == directory}
        reports[key] = dict(grammar=grammar, source_sha256=hashes,
            compiler_bytes=exe.stat().st_size, generated_c_bytes=len(emitted),
            compiler_sha256=hashlib.sha256(exe.read_bytes()).hexdigest(), timings={})
    for task in tasks['candidate']:
        samples = {k:[] for k in compilers}
        for i in range(repeats+1):
            for key in list(compilers)[::(-1 if i%2 else 1)]:
                elapsed = run(*tasks[key][task])
                if i:
                    samples[key].append(elapsed)
        for key in compilers:
            reports[key]['timings'][task] = stats(samples[key])
    for key, report in reports.items():
        report['native_bytes'] = (folder/key).stat().st_size
        for task in ('check_4000','runtime'):
            report[task+'_peak_rss_bytes'] = rss(tasks[key][task][0])
        t = report['timings']
        report['doubling_ratio'] = round(t['check_4000']['median_ms']/t['check_2000']['median_ms'],3)
    for path, data in inputs.items():
        if path.read_bytes() != data:
            raise RuntimeError(f"benchmark input changed: {path}")
    return reports


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--baseline',type=Path)
    parser.add_argument('--names', choices=GRAMMARS, default="uppercase", help="candidate source grammar")
    parser.add_argument('--baseline-names', choices=GRAMMARS, help="baseline source grammar (default legacy)")
    parser.add_argument('--compiler',type=Path,default=Path('build/arnie'))
    parser.add_argument('--output',type=Path,default=Path('build/performance.json'))
    parser.add_argument('--samples',type=int,default=9)
    args = parser.parse_args()
    if args.samples < 5:
        parser.error('at least five samples required')
    compilers = {'candidate':args.compiler.resolve()}
    grammars = {"candidate": args.names}
    if args.baseline_names and not args.baseline:
        parser.error("--baseline-names requires --baseline")
    if args.baseline:
        grammars["baseline"] = args.baseline_names or "legacy"
        compilers['baseline'] = args.baseline.resolve()
    with tempfile.TemporaryDirectory() as d:
        reports = measure(compilers,Path(d),args.samples,grammars)
    warnings = []
    for task,row in reports['candidate']['timings'].items():
        print(f"{task:18} {row['median_ms']:8.3f} ms   MAD {row['mad_ms']:.3f} ms")
        if 'baseline' in reports and slow(reports['baseline']['timings'][task],row):
            warnings.append(task)
    print('2k to 4k scaling:',reports['candidate']['doubling_ratio'])
    print('Review timing regressions:',warnings)
    report = dict(schema=1,system=platform.system(),arch=platform.machine(),
                  commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
                  host_cc=subprocess.check_output(['cc','--version'],text=True).splitlines()[0],
                  iterations=3000000,reports=reports,warnings=warnings)
    args.output.write_text(json.dumps(report,indent=2)+'\n')


if __name__ == '__main__':
    main()
