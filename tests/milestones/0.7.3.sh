#!/bin/sh
set -u
a=${1:?}
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat > sum.arn <<'ARN' || exit 2
LET'S KICK SOME ICE "checksum"
    LIQUID METAL i = 0
    LIQUID METAL sum = 0
    REPEAT i < 1000
        sum += i
        i += 1
    TAKE IT BACK sum

COME OVER AND FIND OUT "skip"
    NO FEAR NEGATIVE

IT'S SHOWTIME
    TALK TO THE HAND "entry"
ARN
rc=0
"$a" bench sum.arn --json >out 2>err || rc=$?
if [ "$rc" = 2 ] && grep -q '^usage: arnie check ' err && ! grep -q 'bench FILE' err; then
    echo 'RED: arnie bench rejected as an unknown command'
    exit 1
fi
[ "$rc" = 0 ] && [ ! -s err ] || { cat err; exit 2; }
python3 - <<'PY' || exit 2
import json, statistics
b, = json.load(open("out"))["benchmarks"]
assert b["name"] == "checksum" and b["checksum"] == sum(range(1000))
s = b["samples_ns"]
assert len(s) == 9 and all(type(n) is int and n >= 0 for n in s)
assert b["warmups"] == 2 and b["operations_per_sample"] == 64
assert b["operations"] == 64 * len(s)
m = statistics.median(s)
assert b["median_ns"] == m
assert b["mad_ns"] == statistics.median(abs(n-m) for n in s)
PY
"$a" fmt sum.arn --stdout >formatted && cmp sum.arn formatted || exit 2
"$a" run sum.arn >out && [ "$(cat out)" = entry ] || exit 2
sed -n '1,7p' sum.arn >only.arn
"$a" bench only.arn >out && grep -q 'checksum' out || exit 2
reject() {
    head -1 sum.arn >bad.arn
    printf '    %s\n' "$1" >>bad.arn
    rc=0
    "$a" check bad.arn 2>err || rc=$?
    [ "$rc" = 1 ] && grep -q "$2" err || exit 2
}
reject 'TAKE IT BACK NEGATIVE' E022
reject 'TALK TO THE HAND 1' E018
reject 'STAY HERE _ = 1' E022
reject 'NO FEAR NEGATIVE' E003
