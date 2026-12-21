#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
python3 - "$1" <<'PY' || exit 2
from pathlib import Path
import os
import resource
import signal
import subprocess as sp
import sys

compiler = sys.argv[1]
cache = Path("cache")
source = Path("main.arn")
# Make the full entry larger than the generated C and the key alone.
source.write_text(("## " + "x"*1024 + "\n")*700 +
                  "IT'S SHOWTIME\n    TALK TO THE HAND 42\n")


def build(name, *args):
    return [compiler, "build", source, "-o", name, *args]


def run(*args):
    result = sp.run(args, capture_output=True, check=True, timeout=30)
    assert not result.stderr, result.stderr
    return result.stdout


run(*build("clean"))
expected = run("./clean")
assert expected == b"42\n"
run(*build("seed", "--cache", cache))
body, = cache.glob("*.body")
complete = body.read_bytes()
limit = len(complete) - 1


def interrupt_at_last_byte():
    signal.signal(signal.SIGXFSZ, signal.SIG_DFL)
    resource.setrlimit(resource.RLIMIT_FSIZE, (limit, limit))


result = sp.run(build("interrupted", "--rebuild", cache),
                preexec_fn=interrupt_at_last_byte, timeout=30)
assert result.returncode == -signal.SIGXFSZ, result
assert body.read_bytes() == complete
pending, = cache.glob("pending-*")
assert pending.stat().st_size == limit
# Simulate a truncated published entry. Both processes must repair or reuse it.
body.write_bytes(complete[:-1])
explain = [compiler, "explain", source, "--cache", cache]
assert run(*explain) == b"miss root\n"
assert pending.exists()
live = cache / f"pending-{os.getpid()}-abcdef"
live.write_bytes(b"in progress")
writers = [sp.Popen(build(name, "--cache", cache), stdout=sp.PIPE, stderr=sp.PIPE)
           for name in ("left", "right")]
for writer in writers:
    out, err = writer.communicate(timeout=30)
    assert writer.returncode == 0 and not out and not err, (out, err)
assert run("./left") == run("./right") == expected
assert body.read_bytes() == complete
assert run(*explain) == b"hit root\n"
assert live.read_bytes() == b"in progress"
live.unlink()
if pending.exists():
    Path("orphan").touch()
assert not set(cache.glob("pending-*")) - {pending}
# Evict the only entry. A rejected program must not refill the cache.
body.unlink()
assert run(*explain) == b"miss root\n"
original = source.read_bytes()
source.write_text("IT'S SHOWTIME\n    TALK TO THE HAND 1 + \"x\"\n")
bad = sp.run(build("bad", "--cache", cache), capture_output=True, timeout=30)
assert bad.returncode == 1 and bad.stderr and not list(cache.glob("*.body")), bad
source.write_bytes(original)
run(*build("restored", "--cache", cache))
assert run("./restored") == expected and body.read_bytes() == complete
PY
if [ -f orphan ]; then
    echo 'RED: concurrent rebuilds leave the interrupted cache write on disk'
    exit 1
fi
