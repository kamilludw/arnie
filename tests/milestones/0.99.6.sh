#!/bin/sh
set -eu
compiler=${1:?}
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >quit.arn <<'ARN' || exit 2
IT'S SHOWTIME
    HASTA LA VISTA, BABY 37
ARN
status=0
"$compiler" run quit.arn >out 2>err || status=$?
if [ "$status" = 1 ] && [ ! -s out ] &&
        grep -Fxq 'quit.arn:2:5: E007: unknown assignment target' err; then
    echo 'RED: explicit exit 37 is parsed as an assignment to HASTA'
    exit 1
fi
[ "$status" = 37 ] && [ ! -s out ] && [ ! -s err ] || { cat err >&2; exit 2; }
