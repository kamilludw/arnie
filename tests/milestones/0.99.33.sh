#!/bin/sh
set -eu
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE KEY = bytes.encode("Jefe")
    STAY HERE MESSAGE = bytes.encode("what do ya want for nothing?")
    STAY HERE TAG = bytes.hmacSha256(KEY, MESSAGE)
    STAY HERE _ = ioStdout(TAG)
ARN
status=0
"$1" check main.arn >out 2>err || status=$?
if [ "$status" = 1 ] && [ ! -s out ] &&
    grep -Fxq 'main.arn:4:27: E004: expected a built-in call' err; then
    echo "RED: bytes.hmacSha256 rejected RFC 4231 test case 2"
    exit 1
fi
[ "$status" = 0 ] && [ ! -s out ] && [ ! -s err ] || { cat err >&2; exit 2; }
"$1" run main.arn >out || exit 2
# RFC 4231, HMAC-SHA-256 test case 2
python3 - <<'PY' || exit 2
from pathlib import Path
expected = bytes.fromhex("5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843")
if Path("out").read_bytes() != expected:
    raise SystemExit("wrong raw tag")
PY
