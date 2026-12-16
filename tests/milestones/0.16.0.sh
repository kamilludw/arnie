#!/bin/sh
set -u
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cat > "$tmp/mixed.arn" <<'ARN' || exit 2
IT'S SHOWTIME
    TALK TO THE HAND 1 + 2 * 3
ARN
"$1" check "$tmp/mixed.arn" || exit 2
"$1" parse "$tmp/mixed.arn" > "$tmp/out" 2> "$tmp/err"
rc=$?
if [ "$rc" = 2 ] && grep -q '^usage: arnie check ' "$tmp/err"; then
    echo 'RED: parse rejected a checked mixed-precedence program'
    exit 1
fi
[ "$rc" = 0 ] && [ ! -s "$tmp/err" ] || exit 2
diff -u - "$tmp/out" <<'TREE' || exit 2
0 INT 35 36 0
1 INT 39 40 1
2 INT 43 44 2
3 * 39 44 1
4 + 35 44 0
5 print 18 44 0
6 entry 0 45 0
7 module 0 45 0
TREE
"$1" parse src/scanner.arn > "$tmp/out" || exit 2
grep -q ' module 0 [0-9]* 0$' "$tmp/out" || exit 2
