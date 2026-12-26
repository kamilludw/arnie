#!/bin/sh
set -eu
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE DIGEST = bytes.sha256(bytes.encode("abc"))
    STAY HERE _ = ioStdout(DIGEST)
ARN
status=0
"$1" check main.arn >out 2>err || status=$?
if [ "$status" = 1 ] && [ ! -s out ] &&
    grep -Fxq 'main.arn:2:30: E004: expected a built-in call' err; then
    echo "RED: bytes.sha256 rejected the abc vector"
    exit 1
fi
[ "$status" = 0 ] && [ ! -s out ] && [ ! -s err ] || { cat err >&2; exit 2; }
"$1" run main.arn >out || exit 2
# RFC 6234, SHA-256 test 1
python3 - <<'PY' || exit 2
from pathlib import Path
expected = bytes.fromhex("ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
if Path("out").read_bytes() != expected:
    raise SystemExit("wrong raw digest for abc")
PY
