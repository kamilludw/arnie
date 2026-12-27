#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >bits.arn <<'ARN' || exit 2
LEARN IT WELL BITS(X: float) int
    TAKE IT BACK float.toBits(X)

IT'S SHOWTIME
    TALK TO THE HAND BITS(-0.0)
    TALK TO THE HAND BITS(float.fromBits(9218868437227405313))
ARN
if "$1" run bits.arn >out 2>err; then
    [ ! -s err ] && printf '%s\n' -9223372036854775808 9218868437227405313 | cmp - out || exit 2
elif [ ! -s out ] && grep -Eq '^bits.arn:2:(18: E019: unknown built-in call|24: E004: expected a built-in call)$' err; then
    echo 'RED: float.toBits is unknown in a pure function preserving negative zero and a signaling NaN'
    exit 1
else
    cat err >&2
    exit 2
fi
