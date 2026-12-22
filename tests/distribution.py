"""Exercise each native archive with an empty home and no checkout access."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

root = Path.cwd()
version = Path("VERSION").read_text().strip()
name = f"arnie-{version}-macos-arm64"
profile = '(version 1)(allow default)(deny file-read* file-write* (subpath (param "ROOT")))'

probe = r"""
test ! -r "$1/VERSION"
shasum -a 256 -c "$2.sha256"
case "$2" in
    *.zip) unzip -q "$2" ;;
    *.tar.gz) tar xzf "$2" ;;
esac
printf x >>"$2"
if shasum -a 256 -c "$2.sha256" >/dev/null 2>&1; then exit 1; fi
mkdir 'user bin'
cd 'user bin'
manager="../$3/manage.py"
manage() { python3 -I "$manager" "$1" .; }
reject() { if manage "$1" 2>err; then exit 1; fi; grep -q '^arnie:' err; }
printf keep >neighbor
ln -s neighbor arnie
reject install
reject remove
test -L arnie
unlink arnie
ln "../$3/arnie" arnie
reject install
reject remove
test -f arnie
unlink arnie
manage install
mkdir other
ln arnie other/arnie
if python3 -I "$manager" remove other 2>err; then exit 1; fi
grep -q '^arnie:' err
test -f other/arnie
test "$(./arnie --version)" = "arnie $4 arm64-apple-macos15.0"
./arnie run "../$3/hello.arn" >out
printf 'Ready to run\n' | cmp - out
printf "IT'S SHOWTIME\n    TALK TO THE HAND UNKNOWN\n" >bad.arn
status=0
./arnie run bad.arn >out 2>err || status=$?
test "$status" = 1 && test ! -s out || exit 1
grep -q 'unknown local' err
reject install
manage remove
test ! -e arnie
test ! -L arnie
manage install
mv arnie saved
cp saved arnie
reject remove
cmp saved arnie
mv -f saved arnie
printf changed >>arnie
reject remove
test -f arnie
test "$(cat neighbor)" = keep
"""

with tempfile.TemporaryDirectory() as dist:
    start = time.monotonic()
    subprocess.run(["make", "package", "DIST=" + dist], check=True)
    print(f"package pair {time.monotonic() - start:.3f}s")
    for suffix in (".tar.gz", ".zip"):
        archive = name + suffix
        with tempfile.TemporaryDirectory() as home:
            for part in (archive, archive + ".sha256"):
                shutil.copyfile(Path(dist) / part, Path(home) / part)
            start = time.monotonic()
            # A caller may redirect the suite log into the denied checkout.
            # Give every child clean descriptors, including Apple's cc shim.
            result = subprocess.run(["sandbox-exec", "-D", f"ROOT={root}", "-p", profile,
                            "/bin/sh", "-eu", "-c", probe, "sh", root, archive, name, version],
                           cwd=home, env=dict(HOME=home, TMPDIR=home, PATH="/usr/bin:/bin"),
                           capture_output=True, text=True, stdin=subprocess.DEVNULL)
            print(result.stdout, end="")
            if result.returncode:
                raise RuntimeError(f"{archive} probe exited {result.returncode}: {result.stderr}")
            print(f"{archive} {(Path(dist) / archive).stat().st_size} bytes, "
                  f"probe {time.monotonic() - start:.3f}s")
