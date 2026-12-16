#!/bin/sh
set -u
a=$1
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cat > "$d/main.arn" <<'ARN'
IT'S SHOWTIME
    STAY HERE result = 42
    TALK TO THE HAND result
ARN
"$a" emit-ir "$d/main.arn" > "$d/main.c" || exit 2
for flag in -O0 -O2; do
    cc -std=c17 "$flag" -DARNIE_ARC_STATS "$d/main.c" -o "$d/test" || exit 2
    "$d/test" > "$d/out" 2> "$d/err" || exit 2
    printf '42\n' | cmp - "$d/out" || exit 2
    grep -q '^ARC allocations=0 live=0 live_bytes=0 retains=0 releases=0$' "$d/err" || exit 2
done
if grep -Eq 'static .* (calc|checked|utf8_length|parse_int|same|arc)\(|s[0-9]+\.i = v[0-9]+;' "$d/main.c"; then
    echo 'RED: scalar print emits unused runtime helpers or copies a slot back to a cell'
    exit 1
fi
cc -std=c17 -Werror=unused-function "$d/main.c" -o "$d/test" || exit 2
