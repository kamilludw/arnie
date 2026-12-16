#!/bin/sh
set -u
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cat > "$tmp/input.arn" <<'ARN' || exit 2
LEARN IT WELL f(x int) int
    TAKE IT BACK x
LEARN IT WELL g(y int) int
    TAKE IT BACK y
ARN
"$1" parse "$tmp/input.arn" > "$tmp/out" 2> "$tmp/err"
[ "$?" = 1 ] || exit 2
cat > "$tmp/old" <<'OLD' || exit 2
expected : at byte 18
expected declaration at byte 31
expected top-level declaration at byte 46
expected declaration at byte 77
expected top-level declaration at byte 92
OLD
if cmp -s "$tmp/old" "$tmp/err"; then
    echo 'RED: recovery lost the second missing colon and diagnosed both function bodies'
    exit 1
fi
diff -u - "$tmp/err" <<'EXPECTED' || exit 2
expected : at byte 18
expected : at byte 64
EXPECTED
