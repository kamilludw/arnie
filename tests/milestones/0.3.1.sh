#!/bin/sh
set -u
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
awk 'BEGIN {
    print "IT\047S SHOWTIME"
    for(i=0;i<4000;i++) print "    STAY HERE x" i " = " i
    for(i=0;i<4000;i++) print "    STAY HERE _ = x" i
}' > "$tmp/names.arn" || exit 2
if "$1" check "$tmp/names.arn" --stats > "$tmp/stats" 2> "$tmp/error"; then
    test ! -s "$tmp/error" || exit 2
    python3 - "$tmp/stats" <<'PY' || exit 2
import json, sys
with open(sys.argv[1]) as stream:
    data = json.load(stream)
if data['emitted_bytes'] != 0 or not 4000 <= data['name_probes'] < 48000:
    sys.exit(str(data))
PY
else
    cat "$tmp/error" >&2
    grep -q '^usage: arnie check FILE' "$tmp/error" || exit 2
    "$1" check "$tmp/names.arn" || exit 2
    echo 'RED: check rejects --stats on a valid 4000-binding program'
    exit 1
fi

# x218 and x500 collide under FNV-1a modulo 8192.
cat > "$tmp/scope.arn" <<'ARN' || exit 2
IT'S SHOWTIME
    STAY HERE x218 = 1
    WHAT IF THIS IS A DREAM AFFIRMATIVE
        STAY HERE x500 = 2
        TALK TO THE HAND x218
        TALK TO THE HAND x500
    TALK TO THE HAND x218
ARN
"$1" check "$tmp/scope.arn" --stats || exit 2
printf '1\n2\n1\n' > "$tmp/expected" || exit 2
"$1" run "$tmp/scope.arn" > "$tmp/out" || exit 2
cmp "$tmp/out" "$tmp/expected" || exit 2
echo '    TALK TO THE HAND x500' >> "$tmp/scope.arn" || exit 2
if "$1" check "$tmp/scope.arn" --stats 2> "$tmp/error"; then exit 2; fi
grep -Fq 'E007: unknown local' "$tmp/error" || exit 2
sed 's/STAY HERE x500/STAY HERE x218/' "$tmp/scope.arn" > "$tmp/shadow.arn" || exit 2
if "$1" check "$tmp/shadow.arn" --stats 2> "$tmp/error"; then exit 2; fi
grep -Fq 'E009: duplicate or shadowed name' "$tmp/error" || exit 2
