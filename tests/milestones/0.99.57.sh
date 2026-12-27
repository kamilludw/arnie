#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >keys.arn <<'ARN' || exit 2
IT'S SHOWTIME
    LIQUID METAL M: {int: string} = {-9223372036854775808: "low", 0: "zero", 9223372036854775807: "high"}
    STAY HERE OLD = M
    M = map.put(M, 0, "new")
    REPEAT K, V in M
        TALK TO THE HAND "{K} {V}"
        M = map.delete(M, K)
    TALK TO THE HAND map.length(M)
    STAY HERE FOUND = OLD[0]
    WHAT IF THIS IS A DREAM FOUND != NO CHANCE
        TALK TO THE HAND FOUND
ARN
if "$1" run keys.arn >out 2>err; then
    [ ! -s err ] && printf '%s\n' '-9223372036854775808 low' '0 new' '9223372036854775807 high' 0 zero | cmp - out || exit 2
elif [ "$?" = 1 ] && [ ! -s out ] && grep -Fxq 'keys.arn:2:25: E017: expected set element or string map key type' err; then
    echo 'RED: integer map key annotation rejected before replacing and iterating signed keys'
    exit 1
else
    cat err >&2
    exit 2
fi
