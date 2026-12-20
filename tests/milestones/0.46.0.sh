#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE VALUES, SEEN, USAGE, KIND, ITEM, ERR = ioOptions("copy", ["--verbose", "--out=FILE", "SRC"])
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND KIND
        TALK TO THE HAND ITEM
        TALK TO THE HAND USAGE
        REPEAT I, VALUE in VALUES
            TALK TO THE HAND SEEN[I]
            TALK TO THE HAND VALUE
    I GUESS NOT
        TALK TO THE HAND ERR == IoError.Argument
ARN
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -qx 'main.arn:2:54: E004: expected SCREAMING_SNAKE_CASE, try IO_OPTIONS' err; then
        echo 'RED: compiler rejects ioOptions with switch, value and positional declarations'
        exit 1
    fi
    exit 2
}
cc -std=c17 -DARNIE_ARC_STATS main.c -o copy || exit 2
check() {
    printf '%b\n%s\n%b' "$1" 'Usage: copy [--verbose] [--out=FILE] SRC [--help]' "$2" >want || exit 2
    shift 2
    ./copy "$@" >log 2>err || exit 2
    grep -q 'live=0 live_bytes=0' err || exit 2
    cmp want log || exit 2
}
check 'help\n' '' --help
check 'missing\nSRC' ''
check 'missing\n--out' '' src --out
check 'duplicate\n--verbose' '' --verbose src --verbose
check 'duplicate\n--out' '' --out=a --out b
check 'unknown\n--other' '' --other
check 'extra\ny' '' x y
check 'ok\n' 'AFFIRMATIVE\n\nAFFIRMATIVE\na b\nAFFIRMATIVE\nx\n' --out 'a b' x --verbose
check 'ok\n' 'NEGATIVE\n\nAFFIRMATIVE\n\nAFFIRMATIVE\n--help\n' --out= -- --help
