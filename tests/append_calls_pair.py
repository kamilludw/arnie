"""Darwin arm64 release sizes, retired instructions, post-inline entries and times."""
from pathlib import Path
import re
import statistics
import subprocess
import sys
import tempfile

from append_calls import workload
from call_updates import run

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from bench import run as timed, slow, stats

# A separate translation unit keeps the hooks out of the measured call graph.
meter = r"""
#include <libproc.h>
#include <stdio.h>
#include <unistd.h>
static unsigned long long calls;
void __cyg_profile_func_enter(void *callee,void *caller) { ++calls; }
void __cyg_profile_func_exit(void *callee,void *caller) {}
__attribute__((destructor)) static void report(void) {
    struct rusage_info_v4 r;
    if (!proc_pid_rusage(getpid(),RUSAGE_INFO_V4,(rusage_info_t *)&r))
        fprintf(stderr,"%llu %llu\n",calls,r.ri_instructions);
}
"""


def measure(compiler, path, exe, expected):
    run(compiler, "build", path, "-o", exe, "--release")
    text = re.search(rb"Section __text: (\d+)", run("size", "-m", exe))
    code = run(compiler, "emit-c", path)
    path.with_suffix(".c").write_bytes(code)
    probe = exe.with_suffix(".probe")
    for flags in (["-finstrument-functions-after-inlining"], []):
        run("cc", "-O2", "-std=c17", "-target", "arm64-apple-macos15.0", *flags,
            path.with_suffix(".c"), path.with_suffix(".o"), "-o", probe)
        instructions = []
        for _ in range(1 if flags else 5):
            p = subprocess.run([probe], capture_output=True, check=True, timeout=60)
            assert p.stdout == expected, p
            count, retired = map(int, p.stderr.split())
            if flags:
                calls = count
                assert calls > 0
            else:
                assert count == 0 and retired > 0
                instructions.append(retired)
    print("C", len(code), "binary", exe.stat().st_size, "text", int(text[1]),
          "calls", calls, "instructions", statistics.median(instructions), instructions)


if len(sys.argv) != 3:
    sys.exit("usage: append_calls_pair.py BASELINE CANDIDATE")
with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "main.arn"
    path.with_suffix(".c").write_text(meter)
    run("cc", "-O2", "-std=c17", "-target", "arm64-apple-macos15.0",
        "-c", path.with_suffix(".c"), "-o", path.with_suffix(".o"))
    for shared in (False, True):
        print("shared" if shared else "local")
        program, expected = workload(shared, 1000000)
        path.write_text(program)
        binaries = [path.with_name(f"app{i}") for i in range(2)]
        for compiler, exe in zip(sys.argv[1:], binaries):
            measure(compiler, path, exe, expected)
        samples = [[], []]
        for pair in range(10):
            for i in (pair % 2, 1-pair % 2):
                elapsed = timed([binaries[i]], expected)
                if pair:
                    samples[i].append(elapsed)
        before, after = map(stats, samples)
        print(before, after, "warning", slow(before, after), flush=True)
