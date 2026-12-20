#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE T, ERR = ioTar(["a"], [bytes.encode("abc")], [420], 1, 3)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND ioWrite("tar", T) == NO CHANCE
    STAY HERE Z, ISSUE = ioZip(["a"], [bytes.encode("abc")], [420], 1, 3)
    WHAT IF THIS IS A DREAM ISSUE == NO CHANCE
        TALK TO THE HAND ioWrite("zip", Z) == NO CHANCE
ARN
"$1" build main.arn -o program 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -Fxq 'main.arn:2:24: E004: expected SCREAMING_SNAKE_CASE, try IO_TAR' err; then
        echo 'RED: ioTar unavailable for deterministic archive build'
        exit 1
    fi
    exit 2
}
printf 'AFFIRMATIVE\nAFFIRMATIVE\n' >expected || exit 2
for run in first second; do
    ./program >actual || exit 2
    cmp expected actual || exit 2
    shasum -a 256 tar zip >"$run" || exit 2
    python3 - <<'PY' || exit 2
import tarfile, zipfile
with tarfile.open("tar") as t:
    assert t.getnames() == ["a"] and t.extractfile("a").read() == b"abc"
    assert t.getmember("a").mode == 0o644 and t.getmember("a").mtime == 0
with zipfile.ZipFile("zip") as z:
    assert z.namelist() == ["a"] and z.read("a") == b"abc"
    assert z.getinfo("a").external_attr >> 16 == 0o100644
PY
    rm tar zip || exit 2
done
cmp first second || exit 2
