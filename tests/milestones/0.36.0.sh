#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE INDEX = string.search("🦋Aa", "a")
    WHAT IF THIS IS A DREAM INDEX != NO CHANCE
        TALK TO THE HAND INDEX
    TALK TO THE HAND string.join(string.split("aaa", "aa"), "|")
    TALK TO THE HAND string.replace("aaa", "aa", "X")
    TALK TO THE HAND string.join(string.split("é🦋", ""), "-")
    TALK TO THE HAND string.replace("é🦋", "", "-")
    TALK TO THE HAND string.trim(" \tABC\n")
ARN
python3 - <<'PY' || exit 2
with open("main.arn", "a") as f:
    print('    TALK TO THE HAND string.join(string.split("' + 'x'*10000 + '", ""), ",")', file=f)
with open("expected", "w") as f:
    print(2, "|a", "Xa", "é-🦋", "-é-🦋-", "ABC", ",".join("x"*10000), sep="\n", file=f)
PY
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -q '^main.arn:2:.*E004: expected a built-in call' err; then
        echo 'RED: string.search rejected before checking Unicode, overlaps and join allocations'
        exit 1
    fi
    exit 2
}
cc -std=c17 -O2 -DARNIE_ARC_STATS main.c -o main || exit 2
./main >out 2>err || exit 2
cmp expected out || exit 2
grep -q '^ARC allocations=10009 live=0 live_bytes=0 ' err || { cat err >&2; exit 2; }
